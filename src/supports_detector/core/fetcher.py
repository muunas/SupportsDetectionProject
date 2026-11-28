"""
Descarga de datos históricos desde Yahoo Finance.

Primer eslabón del pipeline: pide las velas diarias, las agrupa en semanales y
devuelve un ``DataFrame`` con columnas en minúsculas o ``None`` si no hay datos.
"""

from __future__ import annotations

import logging

import pandas as pd
from yahooquery import Ticker

LOGGER = logging.getLogger(__name__)

COLUMNAS_SEMANALES = ("open", "high", "low", "close", "volume")


def descargar_velas_semanales(ticker: str, años: int) -> pd.DataFrame | None:
    """Devuelve las velas semanales de ``ticker`` para los últimos ``años``.

    Retorna ``None`` cuando Yahoo no devuelve datos utilizables para el símbolo.
    """
    try:
        historico = Ticker(ticker).history(period=f"{años}y", interval="1d")

        if historico is None or historico.empty:
            LOGGER.warning("Sin datos históricos para %s", ticker)
            return None

        # yahooquery devuelve un MultiIndex (symbol, date).
        datos = historico.reset_index()

        if "symbol" not in datos.columns:
            LOGGER.warning("Yahoo no devolvió la columna 'symbol' para %s", ticker)
            return None

        datos = datos[datos["symbol"] == ticker]
        if datos.empty:
            LOGGER.warning("Yahoo no devolvió datos válidos para %s", ticker)
            return None

        datos["date"] = pd.to_datetime(datos["date"])
        datos = datos.set_index("date")

        semanales = datos.resample("W").agg(
            {
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            }
        )
        semanales = semanales.dropna()

        if semanales.empty:
            LOGGER.warning("No se pudieron generar velas semanales para %s", ticker)
            return None

        LOGGER.debug("Velas semanales de %s: %s filas", ticker, len(semanales))
        return semanales

    except Exception as exc:  # la API de Yahoo es inestable
        LOGGER.error("Fallo descargando %s: %s", ticker, exc)
        return None
