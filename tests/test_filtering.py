"""Pruebas del filtrado por distancia y del cálculo de distancias."""

from __future__ import annotations

import unittest

import pandas as pd

from supports_detector.core.distance import calcular_distancias
from supports_detector.core.filtering import filtrar_por_distancia
from supports_detector.core.models import Soporte, SoporteCercano


def _soporte(valor: float, dia: int = 1) -> Soporte:
    return Soporte(fecha=pd.Timestamp(2024, 1, dia), valor=valor)


def _cercano(valor: float, distancia: float) -> SoporteCercano:
    return SoporteCercano(soporte=_soporte(valor), distancia_pct=distancia)


class TestCalcularDistancias(unittest.TestCase):
    def test_distancias_ordenadas_y_signo(self) -> None:
        soportes = [_soporte(105.0), _soporte(98.0), _soporte(90.0)]

        cercanos = calcular_distancias(soportes, precio=100.0)

        self.assertEqual([round(c.distancia_pct, 2) for c in cercanos], [2.04, 4.76, 11.11])
        self.assertTrue(cercanos[0].precio_encima)  # 98 está por debajo del precio
        self.assertEqual(cercanos[0].distancia_firmada, cercanos[0].distancia_pct)
        self.assertFalse(cercanos[1].precio_encima)  # 105 está por encima
        self.assertEqual(cercanos[1].distancia_firmada, -cercanos[1].distancia_pct)

    def test_ignora_valores_no_positivos(self) -> None:
        self.assertEqual(calcular_distancias([_soporte(0.0), _soporte(-5.0)], precio=10.0), [])

    def test_sin_soportes(self) -> None:
        self.assertEqual(calcular_distancias([], precio=10.0), [])


class TestFiltrarPorDistancia(unittest.TestCase):
    def test_filtra_por_porcentaje(self) -> None:
        cercanos = [_cercano(100.0, 1.0), _cercano(95.0, 4.0), _cercano(90.0, 8.0)]

        resultado = filtrar_por_distancia(cercanos, max_pct=5.0)

        self.assertEqual([c.distancia_pct for c in resultado], [1.0, 4.0])

    def test_devuelve_lista_vacia_sin_centinelas(self) -> None:
        resultado = filtrar_por_distancia([_cercano(100.0, 20.0)], max_pct=5.0)

        self.assertEqual(resultado, [])
        self.assertIsInstance(resultado, list)

    def test_sin_candidatos(self) -> None:
        self.assertEqual(filtrar_por_distancia([], max_pct=5.0), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
