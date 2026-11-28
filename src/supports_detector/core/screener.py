"""
Orquestación del screener de soportes.

Une descarga, detección, distancia, filtrado y (opcionalmente) generación del
gráfico para cada símbolo. No imprime nada: devuelve :class:`AnalisisTicker`
para que la capa de consola decida cómo mostrarlo.

La generación de gráficos se inyecta como *callback* (ver
:class:`GeneradorGraficos`) para que ``core`` no dependa de ``ui``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol, Sequence

import pandas as pd

from .distance import calcular_distancias
from .fetcher import descargar_velas_semanales
from .filtering import filtrar_por_distancia
from .models import AnalisisTicker, SoporteCercano
from .quotes import Cotizaciones
from .supports import detectar_soportes

LOGGER = logging.getLogger(__name__)


class GeneradorGraficos(Protocol):
    """Contrato del renderizador de gráficos (implementado en ``ui.charts``)."""

    def __call__(
        self,
        df_semanal: pd.DataFrame,
        soportes: Sequence[SoporteCercano],
        ticker: str,
        directorio: Path,
    ) -> Path: ...


@dataclass(frozen=True, slots=True)
class ParametrosScreener:
    """Parámetros de análisis configurables desde la CLI."""

    años: int = 3
    max_pct: float = 5.0
    ventana: int = 2
    visualizador: bool = True
    directorio_graficos: Path = Path("InRangeSupports")


class Screener:
    """Analiza símbolos y devuelve sus soportes cercanos."""

    def __init__(
        self,
        parametros: ParametrosScreener,
        cotizaciones: Cotizaciones | None = None,
        generador_graficos: GeneradorGraficos | None = None,
    ) -> None:
        self.parametros = parametros
        self.cotizaciones = cotizaciones or Cotizaciones()
        self.generador_graficos = generador_graficos

    def analizar(self, simbolo: str) -> AnalisisTicker:
        """Ejecuta el pipeline completo para un símbolo."""
        simbolo = simbolo.strip().upper()
        semanales = descargar_velas_semanales(simbolo, self.parametros.años)
        if semanales is None:
            return AnalisisTicker(simbolo=simbolo, error="sin datos")

        soportes = detectar_soportes(semanales, self.parametros.ventana)
        precio = self.cotizaciones.precio_actual(simbolo)
        if precio is None:
            return AnalisisTicker(
                simbolo=simbolo,
                soportes=tuple(soportes),
                error="sin precio",
            )

        cercanos = filtrar_por_distancia(
            calcular_distancias(soportes, precio),
            self.parametros.max_pct,
        )

        analisis = AnalisisTicker(
            simbolo=simbolo,
            precio_actual=precio,
            soportes=tuple(soportes),
            cercanos=tuple(cercanos),
        )

        if cercanos and self.parametros.visualizador and self.generador_graficos is not None:
            try:
                analisis.grafico = self.generador_graficos(
                    semanales,
                    cercanos,
                    simbolo,
                    self.parametros.directorio_graficos,
                )
            except Exception as exc:  # un gráfico roto no debe abortar el análisis
                LOGGER.error("No se pudo generar el gráfico de %s: %s", simbolo, exc)

        return analisis

    def ejecutar(
        self,
        simbolos: Sequence[str],
        al_analizar: Callable[[AnalisisTicker, int, int], None] | None = None,
    ) -> list[AnalisisTicker]:
        """Analiza todos los símbolos, notificando el progreso por callback."""
        total = len(simbolos)
        resultados: list[AnalisisTicker] = []

        for indice, simbolo in enumerate(simbolos, start=1):
            analisis = self.analizar(simbolo)
            resultados.append(analisis)
            if al_analizar is not None:
                al_analizar(analisis, indice, total)

        return resultados
