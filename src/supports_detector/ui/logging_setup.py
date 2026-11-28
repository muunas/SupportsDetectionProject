"""
Configuración de ``logging`` para que los módulos de ``core`` puedan informar
de avisos y errores sin ensuciar la presentación con ``print``.

El formato se colorea usando la paleta de :mod:`supports_detector.ui.theme`.
"""

from __future__ import annotations

import logging
import sys

from .theme import BOLD, Color, colorear

_NIVELES_COLOR = {
    "DEBUG": Color.GRIS,
    "INFO": Color.BLANCO,
    "WARNING": Color.ROJO,
    "ERROR": Color.ROJO,
    "CRITICAL": Color.ROJO + BOLD,
}


class FormateadorColorido(logging.Formatter):
    """Formateador que colorea el nivel y mantiene el mensaje legible."""

    def format(self, record: logging.LogRecord) -> str:
        nivel = record.levelname
        color = _NIVELES_COLOR.get(nivel, Color.GRIS)
        etiqueta = colorear(f"[{nivel}]", color, BOLD)
        sufijo = f" {colorear(f'({record.name})', Color.GRIS)}" if record.levelno >= logging.WARNING else ""
        mensaje = record.getMessage()
        mensaje = colorear(mensaje, Color.GRIS) if record.levelno < logging.WARNING else colorear(mensaje, color)
        return f"{etiqueta}{sufijo} {mensaje}"


def configurar(verboso: bool = False, silencioso: bool = False) -> None:
    """Instala el handler de consola (idempotente)."""
    if silencioso:
        nivel = logging.ERROR
    elif verboso:
        nivel = logging.DEBUG
    else:
        nivel = logging.WARNING

    raiz = logging.getLogger()
    for handler in list(raiz.handlers):
        if getattr(handler, "_supports_detector", False):
            raiz.removeHandler(handler)

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(FormateadorColorido())
    handler._supports_detector = True  # type: ignore[attr-defined]
    raiz.addHandler(handler)
    raiz.setLevel(nivel)

    # yahooquery y urllib3 son muy habladores en DEBUG.
    for ruidoso in ("yahooquery", "urllib3", "requests"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
