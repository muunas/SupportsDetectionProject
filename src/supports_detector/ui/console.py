"""
Widgets de consola reutilizables (banners, tablas, barras de progreso...).

Todas las funciones escriben directamente en ``stdout`` y usan la paleta de
:mod:`supports_detector.ui.theme`. Se ha centralizado aquí el formato para que
las vistas no manipulen cadenas de colores a mano.
"""

from __future__ import annotations

import sys

from . import theme
from .theme import BOLD, DIM, Color, ancho_visible, colorear, simbolo

#: Ancho por defecto de las cajas y separadores.
ANCHO = 74


def _recortar(texto: str, ancho: int) -> str:
    if ancho_visible(texto) <= ancho:
        return texto
    return theme.quitar_ansi(texto)[: max(0, ancho - 1)] + "…"


def _ajustar(texto: str, ancho: int, alineacion: str = "<") -> str:
    """Rellena ``texto`` hasta ``ancho`` caracteres visibles."""
    texto = _recortar(texto, ancho)
    relleno = " " * max(0, ancho - ancho_visible(texto))
    if alineacion == ">":
        return relleno + texto
    if alineacion == "^":
        izquierda = relleno[: len(relleno) // 2]
        return izquierda + texto + relleno[len(relleno) // 2 :]
    return texto + relleno


# ---------------------------------------------------------------------------
# Estructura
# ---------------------------------------------------------------------------

def linea(caracter: str = "─", ancho: int = ANCHO) -> None:
    """Imprime una línea horizontal tenue."""
    print(colorear(caracter * ancho, Color.GRIS))


def banner(titulo: str, subtitulo: str | None = None, ancho: int = ANCHO) -> None:
    """Caja destacada con el título de la aplicación o de una pantalla."""
    interior = ancho - 4
    print(colorear("╭" + "─" * (ancho - 2) + "╮", Color.AZUL, BOLD))
    print(
        colorear("│", Color.AZUL)
        + " "
        + _ajustar(colorear(titulo.upper(), Color.AZUL, BOLD), interior)
        + " "
        + colorear("│", Color.AZUL)
    )
    if subtitulo:
        print(
            colorear("│", Color.AZUL)
            + " "
            + _ajustar(colorear(subtitulo, Color.GRIS), interior)
            + " "
            + colorear("│", Color.AZUL)
        )
    print(colorear("╰" + "─" * (ancho - 2) + "╯", Color.AZUL, BOLD))


def seccion(titulo: str, ancho: int = ANCHO) -> None:
    """Separador con título, útil para agrupar bloques de salida."""
    texto = f" {titulo.upper()} "
    relleno = max(0, ancho - ancho_visible(texto) - 2)
    izquierda = relleno // 2
    derecha = relleno - izquierda
    print(
        colorear("─" * izquierda, Color.AZUL + BOLD)
        + colorear(texto, Color.AZUL, BOLD)
        + colorear("─" * derecha, Color.AZUL + BOLD)
    )


# ---------------------------------------------------------------------------
# Mensajes
# ---------------------------------------------------------------------------

def info(mensaje: str) -> None:
    print(f"{colorear(simbolo('info'), Color.AZUL)} {colorear(mensaje, Color.GRIS)}")


def ok(mensaje: str) -> None:
    print(f"{colorear(simbolo('ok'), Color.VERDE)} {colorear(mensaje, Color.VERDE)}")


def aviso(mensaje: str) -> None:
    print(f"{colorear(simbolo('aviso'), Color.ROJO)} {colorear(mensaje, Color.ROJO)}")


def error(mensaje: str) -> None:
    print(f"{colorear(simbolo('error'), Color.ROJO)} {colorear(mensaje, Color.ROJO)}")


def tenue(mensaje: str) -> None:
    print(colorear(mensaje, Color.GRIS, DIM))


def item(mensaje: str, color: str | None = None) -> None:
    """Elemento de lista con sangría."""
    texto = colorear(mensaje, color) if color else mensaje
    print(f"  {colorear(simbolo('punto'), Color.GRIS)} {texto}")


def clave_valor(clave: str, valor: str, ancho_clave: int = 24, color_valor: str | None = None) -> None:
    """Línea ``clave ....... valor`` alineada."""
    ancho = max(ancho_clave, len(clave) + 2)
    etiqueta = colorear(clave.ljust(ancho), Color.GRIS)
    contenido = colorear(valor, color_valor) if color_valor else valor
    print(f"  {etiqueta}{contenido}")


def blanco() -> None:
    print()


# ---------------------------------------------------------------------------
# Entrada de datos
# ---------------------------------------------------------------------------

def pregunta(texto: str, simbolo_prompt: str = "→") -> str:
    """``input()`` con el prompt coloreado y sin espacios sobrantes."""
    prompt = colorear(f"{simbolo_prompt} ", Color.AZUL, BOLD) + colorear(texto, Color.BLANCO)
    return input(prompt).strip()


def si_no(texto: str, por_defecto: bool = True) -> bool:
    """Pregunta de sí/no con respuesta por defecto."""
    sufijo = " [S/n] " if por_defecto else " [s/N] "
    respuesta = pregunta(texto + sufijo).lower()
    if not respuesta:
        return por_defecto
    return respuesta in {"s", "si", "sí", "y", "yes"}


# ---------------------------------------------------------------------------
# Tablas y progreso
# ---------------------------------------------------------------------------

def tabla(
    encabezados: list[str],
    filas: list[list[str]],
    alineaciones: list[str] | None = None,
    color_borde: str = Color.AZUL + BOLD,
    color_encabezado: str = Color.AZUL,
) -> None:
    """Tabla con bordes de caja y alineación por columna."""
    columnas = len(encabezados)
    alineaciones = alineaciones or ["<"] * columnas
    anchos = [ancho_visible(str(h)) for h in encabezados]
    for fila in filas:
        for i in range(columnas):
            celda = str(fila[i]) if i < len(fila) else ""
            anchos[i] = max(anchos[i], ancho_visible(celda))

    def borde(izquierda: str, medio: str, derecha: str) -> str:
        tramos = ["─" * (ancho + 2) for ancho in anchos]
        return colorear(izquierda + medio.join(tramos) + derecha, color_borde)

    def fila_texto(celdas: list[str], estilos: tuple[str, ...] = ()) -> str:
        partes = []
        for i, celda in enumerate(celdas):
            contenido = _ajustar(str(celda), anchos[i], alineaciones[i])
            partes.append(" " + colorear(contenido, *estilos) + " ")
        borde_col = colorear("│", color_borde)
        return borde_col + borde_col.join(partes) + borde_col

    print(borde("┌", "┬", "┐"))
    print(fila_texto([str(h) for h in encabezados], (color_encabezado, BOLD)))
    print(borde("├", "┼", "┤"))
    for fila in filas:
        print(fila_texto([str(c) for c in fila]))
    print(borde("└", "┴", "┘"))


def barra_progreso(actual: int, total: int, ancho: int = 22) -> str:
    """Devuelve una barra de progreso coloreada como cadena de texto."""
    total = max(1, total)
    fraccion = min(1.0, max(0.0, actual / total))
    llenas = int(round(fraccion * ancho))
    barra = "█" * llenas + "░" * (ancho - llenas)
    color = Color.VERDE if actual >= total else Color.AZUL
    return (
        f"{colorear(barra, color)} "
        f"{colorear(f'{actual}/{total}', Color.GRIS)} "
        f"{colorear(f'{fraccion * 100:3.0f}%', Color.BLANCO)}"
    )


def barra_variacion(valor: float, maximo_abs: float, ancho: int = 14) -> str:
    """Mini gráfico de barras para porcentajes (verde positivo, rojo negativo)."""
    if maximo_abs <= 0:
        return ""
    celdas = int(round(min(1.0, abs(valor) / maximo_abs) * ancho))
    if celdas == 0:
        return colorear("·", Color.GRIS, DIM)
    color = Color.VERDE if valor >= 0 else Color.ROJO
    return colorear("█" * celdas, color)


def limpiar() -> None:
    """Limpia la pantalla (sin romper si no es una terminal)."""
    if not sys.stdout.isatty():
        return
    print("\033[2J\033[H", end="")
