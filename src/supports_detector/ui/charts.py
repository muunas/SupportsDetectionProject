"""
Generación de gráficos de velas semanales con los soportes detectados.

Se fuerza el backend ``Agg`` porque la aplicación es de consola: los gráficos
solo se guardan en disco y nunca se abren ventanas interactivas.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (debe ir tras ``matplotlib.use``)
import mplfinance as mpf  # noqa: E402
import pandas as pd  # noqa: E402

from ..core.models import Soporte  # noqa: E402

_RENOMBRADOS = {
    "open": "Open",
    "high": "High",
    "low": "Low",
    "close": "Close",
    "volume": "Volume",
}


def nombre_archivo(ticker: str) -> str:
    """Convierte un símbolo en un nombre de archivo seguro."""
    seguro = ticker.strip().upper()
    for caracter in ("/", "\\", ":", "*", "?", '"', "<", ">", "|"):
        seguro = seguro.replace(caracter, "_")
    return f"{seguro}.png"


def guardar_grafico_soportes(
    df_weekly: pd.DataFrame,
    soportes: Sequence[Soporte],
    ticker: str,
    directorio_salida: Path,
) -> Path:
    """Dibuja las velas semanales con los soportes y el precio actual.

    Devuelve la ruta del PNG generado.
    """
    datos = df_weekly.rename(columns=_RENOMBRADOS)
    precio_actual = float(datos["Close"].iloc[-1])

    figura, eje = plt.subplots(figsize=(12, 6))
    figura.patch.set_facecolor("white")
    eje.set_facecolor("white")

    estilo = mpf.make_mpf_style(
        marketcolors=mpf.make_marketcolors(
            up="#00d787", down="#ff5f5f", edge="inherit", wick="inherit"
        ),
        facecolor="white",
        figcolor="white",
        edgecolor="#808080",
        gridcolor="#cccccc",
    )

    mpf.plot(
        datos,
        type="candle",
        ax=eje,
        style=estilo,
        show_nontrading=True,
    )

    for soporte in soportes:
        eje.axhline(
            float(soporte.valor),
            color="#00afff",
            linestyle="--",
            alpha=0.9,
        )

    eje.scatter(
        datos.index[-1],
        precio_actual,
        color="#ff5f5f",
        s=80,
        label="Current Price",
    )

    eje.legend(facecolor="white", edgecolor="#808080", labelcolor="#808080")
    eje.tick_params(colors="#808080")
    eje.set_title(
        f"{ticker} - Supports & Current Price", color="#00afff", fontweight="bold"
    )

    figura.tight_layout()
    directorio_salida.mkdir(parents=True, exist_ok=True)
    ruta = directorio_salida / nombre_archivo(ticker)

    figura.savefig(ruta, facecolor=figura.get_facecolor(), bbox_inches="tight")
    plt.close(figura)
    return ruta
