"""Pruebas del proyecto.

Ejecutar desde la raíz del repositorio con::

    python -m unittest discover -s tests -t .

El paquete añade ``src`` al ``sys.path`` para poder importar
``supports_detector`` sin instalar el proyecto.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SRC = RAIZ / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Los módulos de ``core`` registran avisos con ``logging``: en las pruebas basta
# con silenciarlos para no ensuciar la salida (``assertLogs`` sigue funcionando).
logging.getLogger().addHandler(logging.NullHandler())
