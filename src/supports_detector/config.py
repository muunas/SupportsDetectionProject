"""
Configuración persistente y rutas de la aplicación.

- ``config.json`` guarda la ruta del archivo de tickers y los ajustes de sesión.
- El archivo de tickers es un JSON con la forma ``{"tickers": ["AAPL", ...]}``.

Las rutas se resuelven siempre respecto al directorio del proyecto (o al
directorio del ejecutable cuando la app está empaquetada con PyInstaller), de
forma que la aplicación funcione igual desde cualquier directorio de trabajo.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

LOGGER = logging.getLogger(__name__)

NOMBRE_CONFIG = "config.json"
NOMBRE_TICKERS_POR_DEFECTO = "tickers.json"
VARIABLE_ENTORNO_CONFIG = "SUPPORTS_DETECTOR_CONFIG"
DIRECTORIO_GRAFICOS = "InRangeSupports"

CLAVE_RUTA_TICKERS = "ruta_ticker"
CLAVE_SETTINGS = "settings"


# ---------------------------------------------------------------------------
# Ajustes de sesión
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Settings:
    """Parámetros de análisis configurables por el usuario."""

    años: int = 3
    max_pct: float = 5.0
    ventana: int = 2
    visualizador: bool = True

    @classmethod
    def desde_dict(cls, datos: object) -> "Settings":
        """Construye los ajustes ignorando valores ausentes o corruptos."""
        if not isinstance(datos, dict):
            return cls()

        defecto = cls()

        def _entero(clave: str, actual: int) -> int:
            valor = datos.get(clave)
            try:
                return int(valor) if valor is not None else actual
            except (TypeError, ValueError):
                return actual

        def _flotante(clave: str, actual: float) -> float:
            valor = datos.get(clave)
            try:
                return float(valor) if valor is not None else actual
            except (TypeError, ValueError):
                return actual

        visualizador = datos.get("visualizer", defecto.visualizador)
        if not isinstance(visualizador, bool):
            visualizador = defecto.visualizador

        return cls(
            años=_entero("years", defecto.años),
            max_pct=_flotante("max_pct", defecto.max_pct),
            ventana=_entero("window", defecto.ventana),
            visualizador=visualizador,
        )

    def a_dict(self) -> dict[str, object]:
        return {
            "years": self.años,
            "max_pct": self.max_pct,
            "window": self.ventana,
            "visualizer": self.visualizador,
        }


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------

def directorio_base() -> Path:
    """Directorio raíz del proyecto (o del ejecutable si está empaquetado)."""
    if getattr(sys, "frozen", False):  # pragma: no cover - depende del empaquetado
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True, slots=True)
class Rutas:
    """Rutas relevantes de la aplicación."""

    base: Path
    config: Path
    graficos: Path

    @property
    def tickers_por_defecto(self) -> Path:
        return self.base / NOMBRE_TICKERS_POR_DEFECTO

    @classmethod
    def resolver(cls, base: Path | None = None) -> "Rutas":
        raiz = (base or directorio_base()).resolve()
        return cls(
            base=raiz,
            config=_resolver_config(raiz),
            graficos=raiz / DIRECTORIO_GRAFICOS,
        )


def _resolver_config(base: Path) -> Path:
    desde_entorno = os.environ.get(VARIABLE_ENTORNO_CONFIG)
    if desde_entorno:
        return Path(desde_entorno).expanduser().resolve()

    # Se respeta un config.json en el directorio actual (compatibilidad con
    # versiones anteriores que se lanzaban desde otra carpeta).
    for candidata in (base / NOMBRE_CONFIG, Path.cwd() / NOMBRE_CONFIG):
        if candidata.exists():
            return candidata.resolve()

    return (base / NOMBRE_CONFIG).resolve()


# ---------------------------------------------------------------------------
# Almacén de configuración
# ---------------------------------------------------------------------------

class ConfigStore:
    """Lee y escribe ``config.json`` conservando el resto de claves."""

    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self._datos: dict[str, object] = self._leer()

    def _leer(self) -> dict[str, object]:
        if not self.ruta.exists():
            return {}
        try:
            # ``utf-8-sig`` tolera el BOM que añaden algunos editores de Windows.
            datos = json.loads(self.ruta.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.warning("No se pudo leer %s (%s). Se usarán valores por defecto.", self.ruta, exc)
            return {}
        if not isinstance(datos, dict):
            LOGGER.warning("%s no contiene un objeto JSON válido.", self.ruta)
            return {}
        return datos

    def recargar(self) -> None:
        self._datos = self._leer()

    def guardar(self) -> bool:
        """Persiste la configuración. Devuelve ``True`` si se escribió el archivo."""
        try:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            self.ruta.write_text(
                json.dumps(self._datos, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return True
        except OSError as exc:
            LOGGER.error("No se pudo guardar %s: %s", self.ruta, exc)
            return False

    # -- Archivo de tickers -------------------------------------------------

    def ruta_tickers(self) -> Path | None:
        valor = self._datos.get(CLAVE_RUTA_TICKERS)
        if not isinstance(valor, str) or not valor.strip():
            return None
        return Path(valor).expanduser()

    def guardar_ruta_tickers(self, ruta: Path) -> None:
        self._datos[CLAVE_RUTA_TICKERS] = str(Path(ruta).expanduser())
        self.guardar()

    # -- Ajustes ------------------------------------------------------------

    def cargar_settings(self) -> Settings:
        return Settings.desde_dict(self._datos.get(CLAVE_SETTINGS))

    def guardar_settings(self, settings: Settings) -> None:
        self._datos[CLAVE_SETTINGS] = settings.a_dict()
        self.guardar()


# ---------------------------------------------------------------------------
# Archivo de tickers
# ---------------------------------------------------------------------------

def cargar_tickers(ruta: Path) -> list[str]:
    """Devuelve la lista de tickers del archivo, sin duplicados.

    Lanza ``ValueError`` con un mensaje legible si el archivo no es válido.
    """
    if not ruta.exists():
        raise ValueError(f"No existe el archivo de tickers: {ruta}")

    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se pudo leer {ruta}: {exc}") from exc

    if not isinstance(datos, dict) or "tickers" not in datos:
        raise ValueError(f'{ruta} debe tener la forma {{"tickers": ["AAPL", ...]}}')

    tickers = datos["tickers"]
    if not isinstance(tickers, list):
        raise ValueError(f"La clave 'tickers' de {ruta} debe ser una lista")

    vistos: set[str] = set()
    resultado: list[str] = []
    for ticker in tickers:
        if not isinstance(ticker, str):
            continue
        simbolo = ticker.strip().upper()
        if simbolo and simbolo not in vistos:
            vistos.add(simbolo)
            resultado.append(simbolo)

    if not resultado:
        raise ValueError(f"{ruta} no contiene ningún ticker válido")

    return resultado
