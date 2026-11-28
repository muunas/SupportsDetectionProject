"""
Obtención de precios actuales con caché en memoria.

Evita repetir peticiones a Yahoo para el mismo símbolo durante una sesión (el
pipeline antiguo pedía el precio dos veces por ticker).
"""

from __future__ import annotations

import logging
from typing import Callable

from yahooquery import Ticker

LOGGER = logging.getLogger(__name__)


class Cotizaciones:
    """Servicio de precios de mercado con caché por símbolo."""

    def __init__(self, cliente: Callable[[str], Ticker] | None = None) -> None:
        self._cliente = cliente or Ticker
        self._cache: dict[str, float | None] = {}

    def precio_actual(self, ticker: str) -> float | None:
        """Precio de mercado actual del ``ticker`` (``None`` si no se obtiene)."""
        simbolo = ticker.strip().upper()
        if not simbolo:
            return None

        if simbolo in self._cache:
            return self._cache[simbolo]

        precio = self._descargar(simbolo)
        self._cache[simbolo] = precio
        return precio

    def _descargar(self, simbolo: str) -> float | None:
        try:
            datos = self._cliente(simbolo).price.get(simbolo)
        except Exception as exc:  # la API de Yahoo es inestable
            LOGGER.error("Fallo obteniendo el precio de %s: %s", simbolo, exc)
            return None

        if not datos:
            LOGGER.warning("Sin precio para %s", simbolo)
            return None

        precio = datos.get("regularMarketPrice")
        if precio is None:
            LOGGER.warning("Precio no disponible para %s", simbolo)
            return None

        return float(precio)

    def limpiar_cache(self) -> None:
        self._cache.clear()
