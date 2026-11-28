"""
Aplicación de consola: parseo de argumentos, menú interactivo y acciones.

La clase :class:`Application` es la única que conoce a la vez la configuración,
el almacén de datos y las vistas; el resto de módulos permanece independiente.
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import Sequence

from .. import __version__
from ..config import (
    NOMBRE_TICKERS_POR_DEFECTO,
    ConfigStore,
    Rutas,
    Settings,
    cargar_tickers,
)
from ..core.calculator import calcular_dca
from ..core.percentage import calcular_cambios_porcentuales
from ..core.quotes import Cotizaciones
from ..core.screener import ParametrosScreener, Screener
from ..ui import charts, console, logging_setup
from ..ui import theme
from . import commands, prompts, views

LOGGER = logging.getLogger(__name__)


class Application:
    """Estado y acciones de la aplicación de consola."""

    def __init__(
        self,
        rutas: Rutas,
        store: ConfigStore,
        settings: Settings,
        ruta_tickers: Path | None = None,
    ) -> None:
        self.rutas = rutas
        self.store = store
        self.settings = settings
        self._ruta_tickers = ruta_tickers or store.ruta_tickers()

    # ------------------------------------------------------------------
    # Archivo de tickers
    # ------------------------------------------------------------------

    def resolver_ruta_tickers(self, preguntar: bool = True) -> Path | None:
        """Localiza el archivo de tickers (config, proyecto o carpeta actual)."""
        candidatas = [
            self._ruta_tickers,
            self.rutas.tickers_por_defecto,
            Path.cwd() / NOMBRE_TICKERS_POR_DEFECTO,
        ]
        for candidata in candidatas:
            if candidata and candidata.exists():
                if candidata != self._ruta_tickers:
                    self._ruta_tickers = candidata
                    self.store.guardar_ruta_tickers(candidata)
                return candidata

        if not preguntar:
            return None

        console.aviso("No se ha encontrado el archivo de tickers.")
        ruta = prompts.pedir_texto("Introduce la ruta completa del ticker.json: ")
        candidata = Path(ruta).expanduser()
        if not candidata.exists():
            console.error(f"La ruta no existe: {candidata}")
            return None

        self._ruta_tickers = candidata
        self.store.guardar_ruta_tickers(candidata)
        console.ok(f"Ruta guardada en {self.store.ruta}")
        return candidata

    def leer_tickers(self) -> list[str]:
        """Carga los tickers del archivo configurado (lista vacía si falla)."""
        ruta = self.resolver_ruta_tickers()
        if ruta is None:
            return []
        try:
            return cargar_tickers(ruta)
        except ValueError as exc:
            console.error(str(exc))
            return []

    # ------------------------------------------------------------------
    # Ajustes
    # ------------------------------------------------------------------

    def guardar_settings(self) -> None:
        self.store.guardar_settings(self.settings)

    def parametros_screener(self) -> ParametrosScreener:
        return ParametrosScreener(
            años=self.settings.años,
            max_pct=self.settings.max_pct,
            ventana=self.settings.ventana,
            visualizador=self.settings.visualizador,
            directorio_graficos=self.rutas.graficos,
        )

    def cambiar_anios(self) -> None:
        self.settings.años = prompts.pedir_entero(
            f"Años de histórico [{self.settings.años}]: ", minimo=1
        )
        self.guardar_settings()
        console.ok(f"Años analizados: {self.settings.años}")

    def cambiar_ventana(self) -> None:
        self.settings.ventana = prompts.pedir_entero(
            f"Ventana de pivotes (velas a cada lado) [{self.settings.ventana}]: ", minimo=1
        )
        self.guardar_settings()
        console.ok(f"Ventana de pivotes: {self.settings.ventana}")

    def cambiar_max_pct(self) -> None:
        self.settings.max_pct = prompts.pedir_numero(
            f"Distancia máxima al soporte en % [{self.settings.max_pct:g}]: ", minimo=0.01
        )
        self.guardar_settings()
        console.ok(f"Distancia máxima: {self.settings.max_pct:g}%")

    def cambiar_visualizador(self, activo: bool) -> None:
        self.settings.visualizador = activo
        self.guardar_settings()
        console.ok("Visualizador activado." if activo else "Visualizador desactivado.")

    # ------------------------------------------------------------------
    # Acciones de análisis
    # ------------------------------------------------------------------

    def ejecutar_screener(self) -> None:
        tickers = self.leer_tickers()
        if not tickers:
            console.aviso("No hay tickers que analizar.")
            return

        parametros = self.parametros_screener()
        views.cabecera_screener(
            parametros,
            len(tickers),
            self.resolver_ruta_tickers(preguntar=False),
        )

        screener = Screener(parametros, generador_graficos=charts.guardar_grafico_soportes)
        resultados = screener.ejecutar(
            tickers,
            al_analizar=lambda analisis, indice, total: views.bloque_analisis(
                analisis, indice, total, parametros.max_pct
            ),
        )
        views.resumen_screener(resultados, self.rutas.graficos)

        if self.settings.visualizador:
            self.abrir_carpeta_soportes()

    def analizar_cambios(self) -> None:
        tickers = self.leer_tickers()
        if not tickers:
            console.aviso("No hay tickers que analizar.")
            return

        console.info(f"Consultando variaciones de {len(tickers)} tickers...")
        cambios = calcular_cambios_porcentuales(tickers)
        views.tabla_cambios(cambios)

    def calculadora_dca(self) -> None:
        views.cabecera_calculadora()

        cantidad = prompts.pedir_entero("¿Cuántos niveles quieres? ", minimo=1)
        niveles = [
            prompts.pedir_numero(f"Precio del nivel {indice}: ", minimo=0.0001)
            for indice in range(1, cantidad + 1)
        ]

        nivel_minimo = min(niveles)
        while True:
            stoploss = prompts.pedir_numero("Precio del stoploss: ", minimo=0.0001)
            if stoploss < nivel_minimo:
                break
            console.aviso(f"El stoploss debe ser menor que el nivel más bajo ({nivel_minimo:,.2f}).")

        apuesta = prompts.pedir_numero("Apuesta total (riesgo máximo, ej. 140): ", minimo=0.01)
        ticker = console.pregunta("Ticker para el precio actual (opcional, ej. GOOGL): ").upper()

        precio = None
        if ticker:
            console.tenue("Consultando precio actual...")
            precio = Cotizaciones().precio_actual(ticker)
            if precio is None:
                console.aviso(f"No se pudo obtener el precio actual de {ticker}.")

        try:
            resultado = calcular_dca(niveles, stoploss, apuesta)
        except ValueError as exc:
            console.error(str(exc))
            return

        views.tabla_dca(resultado, ticker, precio)

    # ------------------------------------------------------------------
    # Acciones de mantenimiento
    # ------------------------------------------------------------------

    def _abrir_ruta(self, ruta: Path) -> bool:
        """Abre un archivo o carpeta con la aplicación del sistema."""
        try:
            if os.name == "nt":
                os.startfile(str(ruta))  # type: ignore[attr-defined]
            else:  # pragma: no cover - otros sistemas
                subprocess.Popen(["xdg-open", str(ruta)])
        except OSError as exc:
            console.error(f"No se pudo abrir {ruta}: {exc}")
            return False
        return True

    def editar_tickers(self) -> None:
        ruta = self.resolver_ruta_tickers()
        if ruta is None:
            return

        console.info(f"Abriendo {ruta}...")
        if not self._abrir_ruta(ruta):
            console.tenue(f"Edita el archivo manualmente: {ruta}")
            return

        console.ok("Guarda los cambios y vuelve a la consola.")

    def abrir_carpeta_soportes(self) -> None:
        """Abre en el explorador la carpeta con los gráficos de soportes."""
        directorio = self.rutas.graficos
        if not directorio.exists():
            directorio.mkdir(parents=True, exist_ok=True)
        if self._abrir_ruta(directorio):
            console.ok(f"Carpeta abierta: {directorio}")

    def limpiar_graficos(self) -> None:
        directorio = self.rutas.graficos
        if not directorio.exists():
            console.aviso(f"La carpeta {directorio} no existe.")
            return

        graficos = sorted(directorio.glob("*.png"))
        if not graficos:
            console.aviso("No hay gráficos PNG que eliminar.")
            return

        if not console.si_no(
            f"¿Eliminar {len(graficos)} gráfico(s) de {directorio.name}?",
            por_defecto=False,
        ):
            console.tenue("Operación cancelada.")
            return

        eliminados = 0
        for grafico in graficos:
            try:
                grafico.unlink()
                eliminados += 1
            except OSError as exc:
                console.error(f"No se pudo eliminar {grafico.name}: {exc}")

        console.ok(f"Se eliminaron {eliminados} gráfico(s) PNG.")

    def mostrar_configuracion(self) -> None:
        views.mostrar_configuracion(
            self.settings,
            self.rutas,
            self.resolver_ruta_tickers(preguntar=False),
        )

    def mostrar_ayuda(self) -> None:
        views.mostrar_comandos(commands.construir_comandos())

    # ------------------------------------------------------------------
    # Bucle interactivo
    # ------------------------------------------------------------------

    def ejecutar(self) -> None:
        """Bucle principal de comandos por consola."""
        views.pantalla_inicio(
            commands.construir_comandos(),
            self.settings,
            self.resolver_ruta_tickers(preguntar=False),
        )

        while True:
            try:
                entrada = console.pregunta("", simbolo_prompt=">>>").lower()
            except (KeyboardInterrupt, EOFError):
                console.blanco()
                console.info("Saliendo del programa...")
                return

            if not entrada:
                continue

            if commands.es_comando_de_salida(entrada):
                console.blanco()
                console.info("Cerrando programa...")
                time.sleep(0.3)
                return

            comando = commands.buscar(entrada)
            if comando is None:
                console.aviso(
                    f"Comando no reconocido: '{entrada}'. Escribe 'help' para ver la lista."
                )
                continue

            console.blanco()
            try:
                comando.accion(self)
            except (KeyboardInterrupt, EOFError):
                console.blanco()
                console.aviso("Operación cancelada.")
            except Exception as exc:  # un comando no debe tumbar la aplicación
                LOGGER.exception("Error ejecutando '%s'", comando.nombre)
                console.error(f"Error inesperado: {exc}")


# ---------------------------------------------------------------------------
# Interfaz de línea de comandos
# ---------------------------------------------------------------------------

_SUBCOMANDOS = (
    ("supports", "Analiza los soportes de todos los tickers"),
    ("pctchanges", "Variaciones porcentuales de la última sesión"),
    ("dca", "Calculadora de niveles DCA"),
    ("config", "Muestra la configuración actual"),
    ("clean", "Elimina los gráficos generados"),
    ("menu", "Abre el menú interactivo"),
)


def _parser_comun() -> argparse.ArgumentParser:
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument(
        "--tickers",
        metavar="RUTA",
        default=argparse.SUPPRESS,
        help="Ruta del archivo de tickers (JSON)",
    )
    comun.add_argument(
        "--years",
        type=int,
        metavar="N",
        default=argparse.SUPPRESS,
        help="Años de histórico a analizar",
    )
    comun.add_argument(
        "--max-pct",
        dest="max_pct",
        type=float,
        metavar="PCT",
        default=argparse.SUPPRESS,
        help="Distancia máxima (%%) entre el precio y el soporte",
    )
    comun.add_argument(
        "--window",
        type=int,
        metavar="N",
        default=argparse.SUPPRESS,
        help="Ventana de pivotes (velas a cada lado)",
    )
    comun.add_argument(
        "--viz",
        dest="viz",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Activa la generación de gráficos",
    )
    comun.add_argument(
        "--no-viz",
        dest="viz",
        action="store_false",
        default=argparse.SUPPRESS,
        help="Desactiva la generación de gráficos",
    )
    comun.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Muestra mensajes de depuración",
    )
    comun.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Silencia los avisos",
    )
    comun.add_argument(
        "--no-color",
        dest="no_color",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Desactiva los colores de la salida",
    )
    return comun


def construir_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos de la aplicación."""
    comun = _parser_comun()
    parser = argparse.ArgumentParser(
        prog="supports-detector",
        description="Screener de soportes semanales y calculadora de niveles DCA.",
        parents=[comun],
        epilog="Sin comando se abre el menú interactivo.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="comando", metavar="COMANDO")
    for nombre, ayuda in _SUBCOMANDOS:
        subparsers.add_parser(nombre, parents=[comun], help=ayuda, description=ayuda)
    return parser


def _validar(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    años = getattr(args, "years", None)
    if años is not None and años < 1:
        parser.error("--years debe ser mayor o igual que 1")
    max_pct = getattr(args, "max_pct", None)
    if max_pct is not None and max_pct <= 0:
        parser.error("--max-pct debe ser mayor que 0")
    ventana = getattr(args, "window", None)
    if ventana is not None and ventana < 1:
        parser.error("--window debe ser mayor o igual que 1")


def _aplicar_overrides(settings: Settings, args: argparse.Namespace) -> bool:
    """Aplica los flags de la CLI sobre los ajustes guardados."""
    cambios = False

    años = getattr(args, "years", None)
    if años is not None:
        settings.años = años
        cambios = True

    max_pct = getattr(args, "max_pct", None)
    if max_pct is not None:
        settings.max_pct = max_pct
        cambios = True

    ventana = getattr(args, "window", None)
    if ventana is not None:
        settings.ventana = ventana
        cambios = True

    visualizador = getattr(args, "viz", None)
    if visualizador is not None:
        settings.visualizador = visualizador
        cambios = True

    return cambios


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada de la aplicación."""
    parser = construir_parser()
    args = parser.parse_args(argv)

    if getattr(args, "no_color", False):
        theme.COLOR_ACTIVO = False

    logging_setup.configurar(
        verboso=bool(getattr(args, "verbose", False)),
        silencioso=bool(getattr(args, "quiet", False)),
    )

    _validar(args, parser)

    rutas = Rutas.resolver()
    store = ConfigStore(rutas.config)
    settings = store.cargar_settings()
    if _aplicar_overrides(settings, args):
        store.guardar_settings(settings)

    ruta_tickers = None
    ruta_cli = getattr(args, "tickers", None)
    if ruta_cli:
        ruta_tickers = Path(ruta_cli).expanduser().resolve()
        if not ruta_tickers.exists():
            parser.error(f"El archivo de tickers no existe: {ruta_tickers}")

    app = Application(rutas, store, settings, ruta_tickers=ruta_tickers)

    if args.comando in (None, "menu"):
        try:
            app.ejecutar()
        except KeyboardInterrupt:
            console.blanco()
        return 0

    comando = commands.buscar(args.comando)
    if comando is None:  # pragma: no cover - los subcomandos están controlados
        parser.error(f"Comando desconocido: {args.comando}")

    try:
        comando.accion(app)
    except KeyboardInterrupt:
        console.blanco()
        console.aviso("Operación cancelada.")

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
