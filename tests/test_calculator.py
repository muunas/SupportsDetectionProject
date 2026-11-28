"""Pruebas de la calculadora DCA."""

from __future__ import annotations

import unittest

from supports_detector.core.calculator import calcular_dca, truncar


class TestTruncar(unittest.TestCase):
    def test_trunca_sin_redondear(self) -> None:
        self.assertAlmostEqual(truncar(2.98765, 2), 2.98)
        self.assertAlmostEqual(truncar(1.9999), 1.999)
        self.assertAlmostEqual(truncar(0.0009, 3), 0.0)

    def test_valor_negativo(self) -> None:
        self.assertAlmostEqual(truncar(-1.2345, 2), -1.24)


class TestCalcularDCA(unittest.TestCase):
    def test_reparto_basico(self) -> None:
        resultado = calcular_dca([100.0, 90.0], stoploss=70.0, apuesta_total=140.0)

        # X = 140 / ((100 - 70) + (90 - 70)) = 140 / 50 = 2.8
        self.assertAlmostEqual(resultado.acciones_por_nivel, 2.8)
        self.assertEqual(len(resultado.niveles), 2)
        self.assertAlmostEqual(resultado.niveles[0].riesgo, 2.8 * 30)
        self.assertAlmostEqual(resultado.niveles[1].riesgo, 2.8 * 20)
        self.assertAlmostEqual(resultado.acciones_totales, 5.6)
        self.assertAlmostEqual(resultado.coste_total, 2.8 * 190)

    def test_riesgo_nunca_supera_la_apuesta(self) -> None:
        resultado = calcular_dca([100.0, 95.0, 91.0], stoploss=87.0, apuesta_total=140.0)

        self.assertLessEqual(resultado.riesgo_total, resultado.apuesta_total)
        self.assertTrue(resultado.riesgo_controlado)
        self.assertGreaterEqual(resultado.margen, 0.0)
        # El truncado deja un margen menor que una acción extra de riesgo.
        suma_distancias = (100 - 87) + (95 - 87) + (91 - 87)
        self.assertLess(resultado.margen, suma_distancias * 0.001 + 1e-9)

    def test_niveles_desordenados(self) -> None:
        resultado = calcular_dca([95.0, 100.0], stoploss=90.0, apuesta_total=100.0)

        self.assertAlmostEqual(resultado.acciones_por_nivel, truncar(100 / 15, 3))
        self.assertEqual([nivel.nivel for nivel in resultado.niveles], [1, 2])
        self.assertEqual(resultado.niveles[0].precio, 95.0)

    def test_errores_de_validacion(self) -> None:
        with self.assertRaises(ValueError):
            calcular_dca([], stoploss=10.0, apuesta_total=100.0)

        with self.assertRaises(ValueError):
            calcular_dca([100.0], stoploss=10.0, apuesta_total=0.0)

        with self.assertRaises(ValueError):
            calcular_dca([100.0], stoploss=100.0, apuesta_total=50.0)

        with self.assertRaises(ValueError):
            calcular_dca([100.0], stoploss=120.0, apuesta_total=50.0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
