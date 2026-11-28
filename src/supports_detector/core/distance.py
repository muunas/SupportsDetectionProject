"""
Cálculo de la distancia porcentual entre el precio actual y cada soporte.

La función es pura: el precio se recibe como argumento (lo obtiene
:class:`~supports_detector.core.quotes.Cotizaciones`) para que sea fácil de
testear y para no repetir peticiones de red.
"""

from __future__ import annotations

from typing import Sequence

from .models import Soporte, SoporteCercano


def calcular_distancias(soportes: Sequence[Soporte], precio: float) -> list[SoporteCercano]:
    """Devuelve los soportes con su distancia y los ordena del más cercano al más lejano."""
    resultados: list[SoporteCercano] = []

    for soporte in soportes:
        valor = round(soporte.valor, 2)
        if valor <= 0:
            continue

        distancia_abs = abs(precio - valor)
        distancia_pct = round((distancia_abs / valor) * 100, 2)

        resultados.append(
            SoporteCercano(
                soporte=Soporte(fecha=soporte.fecha, valor=valor),
                distancia_pct=distancia_pct,
                precio_encima=precio > valor,
            )
        )

    resultados.sort(key=lambda cercano: cercano.distancia_pct)
    return resultados
