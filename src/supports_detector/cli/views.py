"""Vistas de la consola: traducen resultados del dominio a texto con color."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .. import __version__
from ..config import Rutas, Settings
from ..core.models import AnalisisTicker, CambioPorcentual, ResultadoDCA
from ..core.screener import ParametrosScreener
from ..ui import console
from ..ui.theme import BOLD, DIM, Color, colorear, simbolo
from .commands import Comando, agrupar


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _fecha(valor: object) -> str:
    formatear = getattr(valor, "strftime", None)
    if callable(formatear):
        return formatear("%Y-%m-%d")
    return str(valor)


def _si_no(valor: bool) -> str:
    return colorear("ON", Color.VERDE) if valor else colorear("OFF", Color.ROJO)


# ---------------------------------------------------------------------------
# Cabeceras
# ---------------------------------------------------------------------------

def pantalla_inicio(comandos: Sequence[Comando], settings: Settings, ruta_tickers: Path | None) -> None:
    """Banner inicial con la configuración activa y los comandos disponibles."""
    console.banner("Supports Detection Project", f"v{__version__} · screener de soportes semanales")
    console.blanco()
    console.seccion("Configuración actual")
    console.clave_valor("Años analizados", str(settings.años))
    console.clave_valor("Distancia máxima", f"{settings.max_pct:g}%")
    console.clave_valor("Ventana de pivotes", str(settings.ventana))
    console.clave_valor("Visualizador", _si_no(settings.visualizador))
    console.clave_valor(
        "Archivo de tickers",
        colorear(str(ruta_tickers), Color.GRIS) if ruta_tickers else colorear("no configurado", Color.ROJO),
    )
    console.blanco()
    mostrar_comandos(comandos)
    console.tenue("Escribe 'help' para volver a ver esta lista.\n")


def mostrar_comandos(comandos: Sequence[Comando]) -> None:
    console.seccion("Comandos disponibles")
    for grupo, elementos in agrupar(comandos).items():
        print(colorear(f"  {grupo}", Color.AZUL, BOLD))
        for comando in elementos:
            print(
                f"    {colorear(comando.nombre.ljust(15), Color.AZUL, BOLD)} "
                f"{colorear(simbolo('flecha'), Color.GRIS)} {comando.descripcion}"
            )
    console.blanco()


def mostrar_configuracion(settings: Settings, rutas: Rutas, ruta_tickers: Path | None) -> None:
    console.banner("Configuración")
    console.clave_valor("Años analizados", str(settings.años))
    console.clave_valor("Distancia máxima", f"{settings.max_pct:g}%")
    console.clave_valor("Ventana de pivotes", str(settings.ventana))
    console.clave_valor("Visualizador", _si_no(settings.visualizador))
    console.clave_valor("Archivo de tickers", str(ruta_tickers) if ruta_tickers else "no configurado", ancho_clave=26)
    console.clave_valor("Archivo de configuración", str(rutas.config), ancho_clave=26)
    console.clave_valor("Carpeta de gráficos", str(rutas.graficos), ancho_clave=26)
    console.blanco()


# ---------------------------------------------------------------------------
# Screener
# ---------------------------------------------------------------------------

def cabecera_screener(parametros: ParametrosScreener, total_tickers: int, ruta_tickers: Path | None) -> None:
    console.banner("Screener de soportes", f"{total_tickers} tickers · últimos {parametros.años} años")
    console.clave_valor("Distancia máxima", f"{parametros.max_pct:g}%")
    console.clave_valor("Ventana de pivotes", str(parametros.ventana))
    console.clave_valor("Visualizador", _si_no(parametros.visualizador))
    console.clave_valor("Archivo de tickers", str(ruta_tickers) if ruta_tickers else "no configurado")
    console.blanco()


def bloque_analisis(analisis: AnalisisTicker, indice: int, total: int, max_pct: float) -> None:
    """Bloque de resultados de un ticker con su barra de progreso."""
    cabecera = colorear(f"[{indice:>3}/{total}]", Color.GRIS)
    print(f"{cabecera} {console.barra_progreso(indice, total)}  {colorear(analisis.simbolo, Color.AZUL, BOLD)}")

    if analisis.error == "sin datos":
        console.item(colorear("sin datos históricos, se omite", Color.ROJO))
        return

    if analisis.precio_actual is None:
        console.item(colorear("no se pudo obtener el precio actual", Color.ROJO))
        return

    print(f"     {'Precio actual':<16}{colorear(f'{analisis.precio_actual:,.2f}', Color.BLANCO, BOLD)}")
    print(f"     {'Soportes':<16}{len(analisis.soportes)} históricos detectados")

    if not analisis.cercanos:
        print(f"     {'En rango':<16}{colorear(f'ninguno dentro de {max_pct:g}%', Color.GRIS)}")
        return

    print(f"     {colorear(f'En rango (≤ {max_pct:g}%)', Color.GRIS)}")
    for cercano in analisis.cercanos:
        color = Color.VERDE if cercano.precio_encima else Color.ROJO
        flecha = simbolo("sube") if cercano.precio_encima else simbolo("baja")
        distancia = colorear(f"{flecha} {cercano.distancia_pct:5.2f}%", color)
        print(
            f"       {colorear(simbolo('punto'), Color.GRIS)} "
            f"{_fecha(cercano.fecha)}  "
            f"{colorear(f'{cercano.valor:>10.2f}', Color.BLANCO)}  {distancia}"
        )

    if analisis.grafico:
        print(
            f"       {colorear(simbolo('grafico'), Color.AZUL)} "
            + colorear(f"gráfico → {analisis.grafico}", Color.GRIS, DIM)
        )


def resumen_screener(resultados: Sequence[AnalisisTicker], ruta_graficos: Path) -> None:
    """Resumen final del screener con los tickers que tienen soportes cerca."""
    con_soportes = [a for a in resultados if a.cercanos]
    sin_datos = [a for a in resultados if a.error == "sin datos"]
    sin_precio = [a for a in resultados if a.error == "sin precio"]
    graficos = [a for a in resultados if a.grafico]

    console.blanco()
    console.banner("Screener completado")
    console.clave_valor("Tickers analizados", str(len(resultados)))
    console.clave_valor("Con soportes en rango", str(len(con_soportes)), color_valor=Color.VERDE)
    console.clave_valor("Sin datos de Yahoo", str(len(sin_datos)), color_valor=Color.ROJO if sin_datos else None)
    console.clave_valor("Sin precio actual", str(len(sin_precio)), color_valor=Color.ROJO if sin_precio else None)
    console.clave_valor("Gráficos generados", str(len(graficos)), color_valor=Color.BLANCO)
    console.clave_valor("Carpeta de gráficos", str(ruta_graficos))

    if not con_soportes:
        console.blanco()
        console.aviso("Ningún ticker tiene soportes dentro del rango configurado.")
        console.blanco()
        return

    console.blanco()
    console.seccion("Tickers con soportes cercanos")
    filas = []
    for analisis in sorted(con_soportes, key=lambda a: a.distancia_minima or 0.0):
        precio = f"{analisis.precio_actual:,.2f}" if analisis.precio_actual is not None else "N/A"
        distancia = f"{analisis.distancia_minima:.2f}%" if analisis.distancia_minima is not None else "-"
        filas.append(
            [
                colorear(analisis.simbolo, Color.AZUL, BOLD),
                precio,
                str(len(analisis.cercanos)),
                colorear(distancia, Color.VERDE),
                colorear("sí", Color.VERDE) if analisis.grafico else colorear("—", Color.GRIS),
            ]
        )
    console.tabla(
        ["Ticker", "Precio", "Soportes", "Dist. mín.", "Gráfico"],
        filas,
        alineaciones=["<", ">", ">", ">", "<"],
    )
    console.blanco()


# ---------------------------------------------------------------------------
# Variaciones porcentuales
# ---------------------------------------------------------------------------

def tabla_cambios(cambios: Sequence[CambioPorcentual]) -> None:
    """Tabla de variaciones con barra de intensidad y recuento al alza/baja."""
    if not cambios:
        console.aviso("No se han podido calcular variaciones porcentuales.")
        return

    maximo_abs = max(abs(cambio.pct) for cambio in cambios) or 1.0
    filas = []
    for cambio in cambios:
        positivo = cambio.pct >= 0
        color = Color.VERDE if positivo else Color.ROJO
        flecha = simbolo("sube") if positivo else simbolo("baja")
        filas.append(
            [
                colorear(cambio.simbolo, Color.AZUL, BOLD),
                colorear(f"{flecha} {cambio.pct:+6.2f}%", color),
                console.barra_variacion(cambio.pct, maximo_abs),
            ]
        )

    console.banner("Variaciones de la última sesión", f"{len(cambios)} tickers")
    console.tabla(["Ticker", "Variación", "Movimiento"], filas, alineaciones=["<", ">", "<"])

    al_alza = sum(1 for cambio in cambios if cambio.pct >= 0)
    console.blanco()
    console.clave_valor("Al alza", str(al_alza), color_valor=Color.VERDE)
    console.clave_valor("A la baja", str(len(cambios) - al_alza), color_valor=Color.ROJO)
    mejor = cambios[-1]
    peor = cambios[0]
    console.clave_valor("Mejor", f"{mejor.simbolo} {mejor.pct:+.2f}%", color_valor=Color.VERDE)
    console.clave_valor("Peor", f"{peor.simbolo} {peor.pct:+.2f}%", color_valor=Color.ROJO)
    console.blanco()


# ---------------------------------------------------------------------------
# Calculadora DCA
# ---------------------------------------------------------------------------

def cabecera_calculadora() -> None:
    console.banner("Calculadora DCA", "Mismo número de acciones en cada nivel")
    console.tenue("El riesgo total se mantiene siempre por debajo de la apuesta.\n")


def _estado_nivel(precio: float, precio_actual: float | None) -> str:
    """Etiqueta coloreada del estado del nivel respecto al precio actual."""
    if precio_actual is None:
        return colorear("—", Color.GRIS)
    if precio_actual > precio:
        return colorear("esperando", Color.GRIS)
    return colorear("activo", Color.VERDE)


def tabla_dca(resultado: ResultadoDCA, ticker: str, precio_actual: float | None) -> None:
    """Desglose por nivel con totales y verificación del riesgo."""
    console.blanco()
    console.seccion("Resultado")

    if ticker:
        console.clave_valor("Ticker", colorear(ticker.upper(), Color.AZUL, BOLD))
    if precio_actual is not None:
        primer_nivel = resultado.niveles[0].precio
        distancia = (precio_actual - primer_nivel) / primer_nivel * 100
        console.clave_valor("Precio actual", f"{precio_actual:,.2f}", color_valor=Color.BLANCO)
        console.clave_valor("Distancia al 1er nivel", f"{distancia:+.2f}%", color_valor=Color.GRIS)

    console.clave_valor("Apuesta total", f"{resultado.apuesta_total:,.2f}", color_valor=Color.BLANCO)
    console.clave_valor("Stoploss", f"{resultado.stoploss:,.2f}", color_valor=Color.ROJO)
    console.clave_valor("Acciones por nivel", f"{resultado.acciones_por_nivel:.3f}", color_valor=Color.VERDE)
    console.blanco()

    filas = []
    for nivel in resultado.niveles:
        filas.append(
            [
                str(nivel.nivel),
                f"{nivel.precio:,.2f}",
                f"{nivel.acciones:.3f}",
                f"{nivel.coste:,.2f}",
                colorear(f"{nivel.riesgo:,.2f}", Color.ROJO),
                _estado_nivel(nivel.precio, precio_actual),
            ]
        )

    filas.append(
        [
            colorear("TOTAL", Color.AZUL, BOLD),
            "",
            colorear(f"{resultado.acciones_totales:.3f}", Color.BLANCO),
            colorear(f"{resultado.coste_total:,.2f}", Color.BLANCO),
            colorear(f"{resultado.riesgo_total:,.2f}", Color.ROJO),
            "",
        ]
    )

    console.tabla(
        ["Nivel", "Precio", "Acciones", "Coste", "Riesgo", "Estado"],
        filas,
        alineaciones=["^", ">", ">", ">", ">", "<"],
    )

    console.blanco()
    if resultado.riesgo_controlado:
        console.ok(
            f"Riesgo total {resultado.riesgo_total:,.2f} ≤ apuesta {resultado.apuesta_total:,.2f} "
            f"(margen {resultado.margen:,.2f})"
        )
    else:
        console.error(
            f"El riesgo total {resultado.riesgo_total:,.2f} supera la apuesta {resultado.apuesta_total:,.2f}"
        )
    console.blanco()
