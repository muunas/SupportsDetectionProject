"""
Paleta de colores y estilos ANSI para la salida por consola.

Se usa la paleta de 256 colores, soportada por Windows Terminal, VS Code y la
mayoría de terminales modernas. En Windows se activa el procesado de secuencias
ANSI (VT) a través de WinAPI; si no es posible, los colores se desactivan
automáticamente para no ensuciar la salida.

Variables de entorno reconocidas:

- ``NO_COLOR``: desactiva los colores (estándar https://no-color.org).
- ``FORCE_COLOR`` / ``SD_COLOR``: fuerza los colores aunque la salida no sea TTY
  (útil al redirigir a un archivo o al usar la app empaquetada con PyInstaller).
"""

from __future__ import annotations

import os
import re
import sys

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
ITALIC = "\033[3m"
UNDERLINE = "\033[4m"

_PATRON_ANSI = re.compile(r"\033\[[0-9;]*m")

# Constante de WinAPI: ENABLE_VIRTUAL_TERMINAL_PROCESSING
_ENABLE_VT_PROCESSING = 0x0004
_STD_OUTPUT_HANDLE = -11


class Color:
    """Códigos ANSI con nombre, para no repetir secuencias por el código."""

    RESET = RESET
    BOLD = BOLD
    DIM = DIM

    GRIS = "\033[38;5;244m"
    BLANCO = "\033[38;5;255m"

    AZUL = "\033[38;5;20m"

    VERDE = "\033[38;5;42m"
    ROJO = "\033[38;5;203m"



def _reconfigurar_salida() -> None:
    """Fuerza UTF-8 en stdout/stderr para poder dibujar cajas y símbolos."""
    for stream in (sys.stdout, sys.stderr):
        reconfigurar = getattr(stream, "reconfigure", None)
        if reconfigurar is None:
            continue
        try:
            reconfigurar(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            # Stream redirigido o ya cerrado: se mantiene la codificación actual.
            pass


def _habilitar_vt_windows() -> bool:
    """Activa las secuencias ANSI en la consola de Windows. Devuelve el éxito."""
    if os.name != "nt":
        return True

    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(_STD_OUTPUT_HANDLE)
        modo = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(modo)):
            return False
        if modo.value & _ENABLE_VT_PROCESSING:
            return True
        return bool(kernel32.SetConsoleMode(handle, modo.value | _ENABLE_VT_PROCESSING))
    except Exception:  # pragma: no cover - depende de la plataforma
        return False


def _detectar_soporte_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR") or os.environ.get("SD_COLOR"):
        return True

    try:
        if not sys.stdout.isatty():
            return False
    except Exception:  # pragma: no cover - streams exóticos
        return False

    return _habilitar_vt_windows()


_reconfigurar_salida()

#: Indica si la salida admite secuencias ANSI.
COLOR_ACTIVO = _detectar_soporte_color()


def colorear(texto: object, *estilos: str) -> str:
    """Envuelve ``texto`` con los estilos ANSI indicados (o lo deja intacto)."""
    texto = str(texto)
    if not COLOR_ACTIVO or not estilos:
        return texto
    return "".join(estilos) + texto + RESET


def quitar_ansi(texto: str) -> str:
    """Elimina las secuencias ANSI de ``texto``."""
    return _PATRON_ANSI.sub("", texto)


def ancho_visible(texto: str) -> int:
    """Longitud real del texto, ignorando los códigos de color."""
    return len(quitar_ansi(texto))


SIMBOLOS = {










    "ok": "[OK]",
    "error": "[X]",
    "aviso": "[!]",
    "info": "[i]",
    "punto": "-",
    "flecha": "->",
    "sube": "^",
    "baja": "v",
    "espera": "...",
    "grafico": "[G]",
}


def simbolo(nombre: str) -> str:
    """Devuelve el símbolo ASCII asociado a ``nombre``."""
    return SIMBOLOS.get(nombre, "-")

def simbolo(nombre: str) -> str:
    """Devuelve el símbolo Unicode asociado a ``nombre``."""
    return SIMBOLOS.get(nombre, "•")
