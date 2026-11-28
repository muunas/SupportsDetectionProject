"""
Cambios porcentuales de la última sesión para una lista de tickers.

Se hace una única petición a Yahoo (``period="5d"``) y se calcula la variación
entre los dos últimos cierres disponibles de cada símbolo.
"""

from __future__ import annotations

import logging
from typing import Sequence

from yahooquery import Ticker

from .models import CambioPorcentual

LOGGER = logging.getLogger(__name__)


def calcular_cambios_porcentuales(tickers: Sequence[str]) -> list[CambioPorcentual]:
    """Devuelve las variaciones porcentuales ordenadas de menor a mayor.

    # Yahoo está fallando con period="2d", de ahí el ``period="5d"``.
    """
    simbolos = [t.strip().upper() for t in tickers if t and t.strip()]
    if not simbolos:
        return []

    try:
        historico = Ticker(simbolos).history(period="5d", interval="1d")
    except Exception as exc:  # la API de Yahoo es inestable
        LOGGER.error("Fallo descargando variaciones: %s", exc)
        return []

    resultados: list[CambioPorcentual] = []

    for simbolo in simbolos:
        try:
            datos = historico.loc[simbolo]
        except (KeyError, IndexError):
            LOGGER.debug("Sin histórico para %s", simbolo)
            continue

        if "close" not in datos.columns:
            LOGGER.debug("Columnas corruptas para %s", simbolo)
            continue

        cierres = datos.dropna(subset=["close"])["close"].tolist()
        if len(cierres) < 2:
            LOGGER.debug("Histórico insuficiente para %s", simbolo)
            continue

        pct = ((cierres[-1] - cierres[-2]) / cierres[-2]) * 100
        resultados.append(CambioPorcentual(simbolo=simbolo, pct=round(pct, 2)))

    resultados.sort(key=lambda cambio: cambio.pct)
    return resultados
