"""Pruebas de la orquestación del screener (sin red)."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from supports_detector.core import screener as modulo
from supports_detector.core.screener import ParametrosScreener, Screener


def _velas() -> pd.DataFrame:
    indice = pd.date_range("2024-01-07", periods=6, freq="W")
    closes = [122.0, 114.0, 121.0, 112.0, 120.0, 132.0]
    return pd.DataFrame(
        {
            "open": closes,
            "high": [valor + 5 for valor in closes],
            "low": [120.0, 110.0, 119.0, 108.0, 118.0, 130.0],
            "close": closes,
            "volume": [1_000] * len(closes),
        },
        index=indice,
    )


class _CotizacionesFalsas:
    def __init__(self, precios: dict[str, float | None]) -> None:
        self.precios = precios
        self.consultas: list[str] = []

    def precio_actual(self, ticker: str) -> float | None:
        self.consultas.append(ticker)
        return self.precios.get(ticker)


class TestScreener(unittest.TestCase):
    def setUp(self) -> None:
        self.parametros = ParametrosScreener(
            años=1,
            max_pct=5.0,
            ventana=1,
            visualizador=False,
            directorio_graficos=Path("InRangeSupports"),
        )
        self.cotizaciones = _CotizacionesFalsas({"AAPL": 110.0})

    def _screener(self, **kwargs: object) -> Screener:
        return Screener(self.parametros, cotizaciones=self.cotizaciones, **kwargs)  # type: ignore[arg-type]

    def test_analiza_soportes_cercanos(self) -> None:
        screener = self._screener()
        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=_velas()):
            analisis = screener.analizar("aapl")

        self.assertEqual(analisis.simbolo, "AAPL")
        self.assertEqual(analisis.precio_actual, 110.0)
        self.assertEqual(len(analisis.soportes), 2)
        self.assertEqual([round(c.valor, 2) for c in analisis.cercanos], [110.0, 108.0])
        self.assertAlmostEqual(analisis.distancia_minima or 0.0, 0.0)
        self.assertIsNone(analisis.grafico)
        self.assertEqual(self.cotizaciones.consultas, ["AAPL"])

    def test_sin_datos_historicos(self) -> None:
        screener = self._screener()
        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=None):
            analisis = screener.analizar("AAPL")

        self.assertEqual(analisis.error, "sin datos")
        self.assertEqual(self.cotizaciones.consultas, [])

    def test_sin_precio_actual(self) -> None:
        self.cotizaciones.precios["AAPL"] = None
        screener = self._screener()
        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=_velas()):
            analisis = screener.analizar("AAPL")

        self.assertEqual(analisis.error, "sin precio")
        self.assertEqual(len(analisis.soportes), 2)
        self.assertEqual(analisis.cercanos, ())

    def test_invoca_el_generador_de_graficos(self) -> None:
        self.parametros = ParametrosScreener(
            años=1, max_pct=5.0, ventana=1, visualizador=True, directorio_graficos=Path("tmp")
        )
        llamadas: list[tuple[str, Path]] = []

        def generador(df, soportes, ticker, directorio):
            llamadas.append((ticker, directorio))
            return directorio / f"{ticker}.png"

        screener = self._screener(generador_graficos=generador)
        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=_velas()):
            analisis = screener.analizar("AAPL")

        self.assertEqual(llamadas, [("AAPL", Path("tmp"))])
        self.assertEqual(analisis.grafico, Path("tmp") / "AAPL.png")

    def test_un_grafico_roto_no_aborta(self) -> None:
        self.parametros = ParametrosScreener(
            años=1, max_pct=5.0, ventana=1, visualizador=True, directorio_graficos=Path("tmp")
        )

        def generador(*_args, **_kwargs):
            raise RuntimeError("matplotlib roto")

        screener = self._screener(generador_graficos=generador)
        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=_velas()):
            with self.assertLogs(modulo.LOGGER, level="ERROR"):
                analisis = screener.analizar("AAPL")

        self.assertIsNone(analisis.grafico)
        self.assertEqual(len(analisis.cercanos), 2)

    def test_ejecutar_notifica_el_progreso(self) -> None:
        self.cotizaciones.precios.update({"MSFT": 110.0})
        screener = self._screener()
        progreso: list[tuple[str, int, int]] = []

        with mock.patch.object(modulo, "descargar_velas_semanales", return_value=_velas()):
            resultados = screener.ejecutar(
                ["AAPL", "MSFT"],
                al_analizar=lambda analisis, indice, total: progreso.append(
                    (analisis.simbolo, indice, total)
                ),
            )

        self.assertEqual([resultado.simbolo for resultado in resultados], ["AAPL", "MSFT"])
        self.assertEqual(progreso, [("AAPL", 1, 2), ("MSFT", 2, 2)])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
