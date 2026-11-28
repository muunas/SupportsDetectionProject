"""
Calculadora DCA (lógica pura, sin entrada/salida).

La idea: se compra SIEMPRE el mismo número de acciones X en cada nivel, de modo
que la pérdida total si salta el stoploss (común a todos los niveles) sea lo
más cercana posible a la apuesta total, pero SIEMPRE por debajo.

    X * (E1 - SL) + X * (E2 - SL) + ... + X * (En - SL) = Total
    X = Total / suma(Ei - SL)

Como X casi nunca es un número "bonito", se trunca (no se redondea) a 3
decimales para garantizar que el riesgo total nunca supere la apuesta.
"""

from __future__ import annotations

import math
from typing import Sequence

from .models import NivelDCA, ResultadoDCA


def truncar(valor: float, decimales: int = 3) -> float:
    """Trunca ``valor`` hacia abajo con ``decimales`` posiciones."""
    factor = 10**decimales
    return math.floor(valor * factor) / factor


def calcular_dca(
    niveles: Sequence[float],
    stoploss: float,
    apuesta_total: float,
) -> ResultadoDCA:
    """Calcula el reparto de acciones por nivel para un riesgo fijo.

    Lanza ``ValueError`` si los datos no son válidos.
    """
    if not niveles:
        raise ValueError("Debes indicar al menos un nivel.")

    if apuesta_total <= 0:
        raise ValueError("La apuesta total debe ser mayor que 0.")

    nivel_minimo = min(niveles)
    if stoploss >= nivel_minimo:
        raise ValueError(
            f"El stoploss ({stoploss:g}) debe ser menor que el nivel más bajo ({nivel_minimo:g})."
        )

    suma_distancias = sum(nivel - stoploss for nivel in niveles)
    if suma_distancias <= 0:
        raise ValueError("La suma de distancias hasta el stoploss no es válida.")

    acciones_por_nivel = truncar(apuesta_total / suma_distancias, 3)

    desglose = tuple(
        NivelDCA(
            nivel=indice,
            precio=float(precio),
            acciones=acciones_por_nivel,
            coste=acciones_por_nivel * precio,
            riesgo=acciones_por_nivel * (precio - stoploss),
        )
        for indice, precio in enumerate(niveles, start=1)
    )

    return ResultadoDCA(
        acciones_por_nivel=acciones_por_nivel,
        niveles=desglose,
        riesgo_total=sum(nivel.riesgo for nivel in desglose),
        coste_total=sum(nivel.coste for nivel in desglose),
        acciones_totales=acciones_por_nivel * len(desglose),
        apuesta_total=float(apuesta_total),
        stoploss=float(stoploss),
    )
