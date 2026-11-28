"""Pruebas de la detección de soportes sobre velas semanales."""

from __future__ import annotations

import unittest

import pandas as pd

from supports_detector.core.supports import detectar_soportes


def _velas(lows: list[float], closes: list[float]) -> pd.DataFrame:
    """Construye un DataFrame semanal mínimo con las series indicadas."""
    indice = pd.date_range("2024-01-07", periods=len(lows), freq="W")
    return pd.DataFrame(
        {
            "open": closes,
            "high": [valor + 5 for valor in closes],
            "low": lows,
            "close": closes,
            "volume": [1_000] * len(lows),
        },
        index=indice,
    )


class TestDetectarSoportes(unittest.TestCase):
    def test_detecta_pivot_minimo(self) -> None:
        df = _velas(
            lows=[100.0, 90.0, 80.0, 95.0, 100.0],
            closes=[102.0, 92.0, 85.0, 97.0, 102.0],
        )

        soportes = detectar_soportes(df, ventana=1)

        self.assertEqual(len(soportes), 1)
        self.assertAlmostEqual(soportes[0].valor, 80.0)
        self.assertEqual(soportes[0].fecha, df.index[2])

    def test_ignora_pivot_roto_por_un_cierre(self) -> None:
        df = _velas(
            lows=[100.0, 90.0, 80.0, 95.0, 100.0],
            closes=[102.0, 92.0, 85.0, 97.0, 75.0],
        )

        self.assertEqual(detectar_soportes(df, ventana=1), [])

    def test_varios_soportes_ordenados_por_fecha(self) -> None:
        df = _velas(
            lows=[120.0, 110.0, 119.0, 108.0, 118.0, 130.0],
            closes=[122.0, 114.0, 121.0, 112.0, 120.0, 132.0],
        )

        soportes = detectar_soportes(df, ventana=1)

        self.assertEqual([round(soporte.valor, 2) for soporte in soportes], [110.0, 108.0])
        self.assertEqual([soporte.fecha for soporte in soportes], [df.index[1], df.index[3]])

    def test_ventana_demasiado_grande_no_encuentra_nada(self) -> None:
        df = _velas(lows=[100.0, 90.0, 80.0], closes=[102.0, 92.0, 85.0])
        self.assertEqual(detectar_soportes(df, ventana=5), [])

    def test_ventana_invalida(self) -> None:
        df = _velas(lows=[100.0, 90.0, 80.0], closes=[102.0, 92.0, 85.0])
        with self.assertRaises(ValueError):
            detectar_soportes(df, ventana=0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
