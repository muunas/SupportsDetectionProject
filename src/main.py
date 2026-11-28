"""
Punto de entrada del proyecto.

Mantiene la compatibilidad con ``python src/main.py`` (y con el ejecutable de
PyInstaller) delegando toda la lógica en el paquete ``supports_detector``.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ_SRC = Path(__file__).resolve().parent
if str(RAIZ_SRC) not in sys.path:
    sys.path.insert(0, str(RAIZ_SRC))

from supports_detector.cli.app import main  # noqa: E402  (tras ajustar sys.path)

if __name__ == "__main__":
    raise SystemExit(main())
