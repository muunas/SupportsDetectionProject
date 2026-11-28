"""
Detección de soportes sobre velas semanales.

Un soporte es un mínimo pivot que, además, no ha sido roto por ningún cierre
posterior. El parámetro ``ventana`` define cuántas velas a cada lado deben tener
un mínimo más alto para considerar el punto un pivot válido.
"""

from __future__ import annotations

import pandas as pd

from .models import Soporte


def detectar_soportes(df_weekly: pd.DataFrame, ventana: int = 2) -> list[Soporte]:
    """Devuelve la lista de soportes válidos ordenados por fecha.

    Lanza ``ValueError`` si ``ventana`` no es un entero positivo.
    """
    if ventana < 1:
        raise ValueError("La ventana debe ser un entero mayor o igual que 1.")

    lows = df_weekly["low"]
    closes = df_weekly["close"]
    soportes: list[Soporte] = []

    for i in range(ventana, len(df_weekly) - ventana):
        # 1. Pivot mínimo: el mínimo de la ventana debe ser esta vela.
        if lows.iloc[i] != lows.iloc[i - ventana : i + ventana + 1].min():
            continue

        valor = lows.iloc[i]

        # 2. El soporte sigue vigente: ningún cierre posterior lo perfora.
        if (closes.iloc[i + 1 :] < valor).any():
            continue

        soportes.append(Soporte(fecha=df_weekly.index[i], valor=float(valor)))

    return soportes
