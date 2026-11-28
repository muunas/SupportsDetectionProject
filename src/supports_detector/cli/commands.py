"""Registro de comandos disponibles en la consola.

Cada comando es un objeto inmutable con su nombre principal, alias, grupo y la
acción a ejecutar. Añadir un comando nuevo es tan simple como agregar una
entrada a :func:`construir_comandos`, sin tocar el bucle de la aplicación.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Iterable

if TYPE_CHECKING:  # pragma: no cover - solo para tipado
    from .app import Application

GRUPO_ANALISIS = "Análisis"
GRUPO_HERRAMIENTAS = "Herramientas"
GRUPO_CONFIGURACION = "Configuración"
GRUPO_SISTEMA = "Sistema"


@dataclass(frozen=True, slots=True)
class Comando:
    """Comando de consola."""

    nombre: str
    descripcion: str
    grupo: str
    accion: Callable[["Application"], None]
    alias: tuple[str, ...] = ()

    @property
    def nombres(self) -> tuple[str, ...]:
        return (self.nombre, *self.alias)


def construir_comandos() -> list[Comando]:
    """Devuelve el catálogo completo de comandos."""
    return [
        Comando(
            nombre="supports",
            descripcion="Analizar soportes de todos los tickers",
            grupo=GRUPO_ANALISIS,
            accion=lambda app: app.ejecutar_screener(),
            alias=("soportes", "s"),
        ),
        Comando(
            nombre="pctchanges",
            descripcion="Variaciones porcentuales de la última sesión",
            grupo=GRUPO_ANALISIS,
            accion=lambda app: app.analizar_cambios(),
            alias=("cambios", "pct"),
        ),
        Comando(
            nombre="dca",
            descripcion="Calculadora de niveles DCA",
            grupo=GRUPO_HERRAMIENTAS,
            accion=lambda app: app.calculadora_dca(),
            alias=("calculadora", "dca_calculator"),
        ),
        Comando(
            nombre="set_years",
            descripcion="Cambiar los años de histórico analizados",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.cambiar_anios(),
        ),
        Comando(
            nombre="set_window",
            descripcion="Cambiar la ventana de detección de pivotes",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.cambiar_ventana(),
        ),
        Comando(
            nombre="set_max_pct",
            descripcion="Cambiar la distancia máxima a los soportes",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.cambiar_max_pct(),
        ),
        Comando(
            nombre="viz_on",
            descripcion="Activar la generación de gráficos",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.cambiar_visualizador(True),
        ),
        Comando(
            nombre="viz_off",
            descripcion="Desactivar la generación de gráficos",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.cambiar_visualizador(False),
        ),
        Comando(
            nombre="edit_tickers",
            descripcion="Abrir el archivo de tickers en el editor",
            grupo=GRUPO_CONFIGURACION,
            accion=lambda app: app.editar_tickers(),
            alias=("editar",),
        ),
        Comando(
            nombre="config",
            descripcion="Mostrar la configuración actual",
            grupo=GRUPO_SISTEMA,
            accion=lambda app: app.mostrar_configuracion(),
            alias=("status", "cfg"),
        ),
        Comando(
            nombre="clean_supports",
            descripcion="Borrar los gráficos generados en InRangeSupports",
            grupo=GRUPO_SISTEMA,
            accion=lambda app: app.limpiar_graficos(),
            alias=("limpiar", "clean", "clear_supports"),
        ),
        Comando(
            nombre="open_foundsupports",
            descripcion="Abrir la carpeta con los gráficos de soportes",
            grupo=GRUPO_SISTEMA,
            accion=lambda app: app.abrir_carpeta_soportes(),
            alias=("abrir_carpeta", "open_supports"),
        ),
        Comando(
            nombre="help",
            descripcion="Mostrar esta ayuda",
            grupo=GRUPO_SISTEMA,
            accion=lambda app: app.mostrar_ayuda(),
            alias=("menu", "ayuda", "?"),
        ),
        Comando(
            nombre="exit",
            descripcion="Salir del programa",
            grupo=GRUPO_SISTEMA,
            accion=lambda app: None,
            alias=("salir", "quit", "q"),
        ),
    ]


def buscar(texto: str, comandos: Iterable[Comando] | None = None) -> Comando | None:
    """Busca un comando por nombre o alias (sin distinguir mayúsculas)."""
    normalizado = texto.strip().lower()
    for comando in comandos or construir_comandos():
        if normalizado in comando.nombres:
            return comando
    return None


def agrupar(comandos: Iterable[Comando]) -> dict[str, list[Comando]]:
    """Agrupa los comandos por categoría conservando el orden de declaración."""
    grupos: dict[str, list[Comando]] = {}
    for comando in comandos:
        grupos.setdefault(comando.grupo, []).append(comando)
    return grupos


def es_comando_de_salida(texto: str) -> bool:
    return texto.strip().lower() in {"exit", "salir", "quit", "q"}
