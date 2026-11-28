"""Pruebas del servicio de cotizaciones (sin acceso a red)."""

from __future__ import annotations

import unittest

from supports_detector.core.quotes import Cotizaciones


class _TickerFalso:
    """Imita la parte de ``yahooquery.Ticker`` que usa :class:`Cotizaciones`."""

    def __init__(self, simbolo: str, precio: float | None, falla: bool = False) -> None:
        self.simbolo = simbolo
        self.precio = precio
        self.falla = falla

    @property
    def price(self) -> dict[str, dict[str, float]]:
        if self.falla:
            raise RuntimeError("Yahoo caído")
        if self.precio is None:
            return {}
        return {self.simbolo: {"regularMarketPrice": self.precio}}


class TestCotizaciones(unittest.TestCase):
    def test_obtiene_el_precio(self) -> None:
        cotizaciones = Cotizaciones(cliente=lambda simbolo: _TickerFalso(simbolo, 123.45))

        self.assertAlmostEqual(cotizaciones.precio_actual("aapl"), 123.45)

    def test_cachea_una_sola_peticion(self) -> None:
        llamadas: list[str] = []

        def cliente(simbolo: str) -> _TickerFalso:
            llamadas.append(simbolo)
            return _TickerFalso(simbolo, 10.0)

        cotizaciones = Cotizaciones(cliente=cliente)

        cotizaciones.precio_actual("AAPL")
        cotizaciones.precio_actual(" aapl ")
        self.assertEqual(llamadas, ["AAPL"])

        cotizaciones.limpiar_cache()
        cotizaciones.precio_actual("AAPL")
        self.assertEqual(llamadas, ["AAPL", "AAPL"])

    def test_simbolo_vacio(self) -> None:
        cotizaciones = Cotizaciones(cliente=lambda simbolo: _TickerFalso(simbolo, 1.0))
        self.assertIsNone(cotizaciones.precio_actual("   "))

    def test_sin_precio_disponible(self) -> None:
        cotizaciones = Cotizaciones(cliente=lambda simbolo: _TickerFalso(simbolo, None))
        self.assertIsNone(cotizaciones.precio_actual("AAPL"))

    def test_error_de_red_devuelve_none(self) -> None:
        cotizaciones = Cotizaciones(
            cliente=lambda simbolo: _TickerFalso(simbolo, 1.0, falla=True)
        )
        self.assertIsNone(cotizaciones.precio_actual("AAPL"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
