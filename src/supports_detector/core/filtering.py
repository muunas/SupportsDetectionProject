"""Filtrado de soportes por distancia máxima al precio actual."""

from __future__ import annotations

from typing import Sequence

from .models import SoporteCercano


def filtrar_por_distancia(
    cercanos: Sequence[SoporteCercano],
    max_pct: float,
) -> list[SoporteCercano]:
    """Devuelve los soportes cuya distancia porcentual no supera ``max_pct``.

    A diferencia de la versión anterior, no devuelve ningún valor centinela:
    una lista vacía significa simplemente "ningún soporte dentro del rango".
    """
    return [cercano for cercano in cercanos if cercano.distancia_pct <= max_pct]
