"""Modelos de datos del dominio (tipados y sin dependencias de presentación)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import pandas as pd


@dataclass(frozen=True, slots=True)
class Soporte:
    """Mínimo pivot semanal que no ha sido roto por los cierres posteriores."""

    fecha: pd.Timestamp
    valor: float


@dataclass(frozen=True, slots=True)
class SoporteCercano:
    """Soporte junto a su distancia porcentual respecto al precio actual."""

    soporte: Soporte
    distancia_pct: float
    precio_encima: bool = True

    @property
    def fecha(self) -> pd.Timestamp:
        return self.soporte.fecha

    @property
    def valor(self) -> float:
        return self.soporte.valor

    @property
    def distancia_firmada(self) -> float:
        """Distancia con signo: positiva si el precio está sobre el soporte."""
        return self.distancia_pct if self.precio_encima else -self.distancia_pct


@dataclass(frozen=True, slots=True)
class CambioPorcentual:
    """Variación porcentual de un ticker en la última sesión."""

    simbolo: str
    pct: float


@dataclass(frozen=True, slots=True)
class NivelDCA:
    """Una entrada individual del desglose DCA."""

    nivel: int
    precio: float
    acciones: float
    coste: float
    riesgo: float


@dataclass(frozen=True, slots=True)
class ResultadoDCA:
    """Resultado completo del cálculo de niveles DCA."""

    acciones_por_nivel: float
    niveles: tuple[NivelDCA, ...]
    riesgo_total: float
    coste_total: float
    acciones_totales: float
    apuesta_total: float
    stoploss: float

    @property
    def margen(self) -> float:
        """Riesgo que queda sin usar respecto a la apuesta total."""
        return self.apuesta_total - self.riesgo_total

    @property
    def riesgo_controlado(self) -> bool:
        """``True`` si el riesgo total no supera la apuesta."""
        return self.riesgo_total <= self.apuesta_total


@dataclass(slots=True)
class AnalisisTicker:
    """Resultado del screener para un único símbolo."""

    simbolo: str
    precio_actual: float | None = None
    soportes: Sequence[Soporte] = field(default_factory=tuple)
    cercanos: Sequence[SoporteCercano] = field(default_factory=tuple)
    grafico: Path | None = None
    error: str | None = None

    @property
    def tiene_soportes_cercanos(self) -> bool:
        return bool(self.cercanos)

    @property
    def distancia_minima(self) -> float | None:
        if not self.cercanos:
            return None
        return min(c.distancia_pct for c in self.cercanos)
