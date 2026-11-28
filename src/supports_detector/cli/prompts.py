"""Entrada de datos por consola con validación y reintentos."""

from __future__ import annotations

from ..ui import console


def pedir_texto(mensaje: str, permitir_vacio: bool = False) -> str:
    """Pide un texto por consola hasta que no esté vacío (salvo permiso explícito)."""
    while True:
        respuesta = console.pregunta(mensaje)
        if respuesta or permitir_vacio:
            return respuesta
        console.aviso("El valor no puede estar vacío.")


def pedir_numero(mensaje: str, minimo: float | None = None) -> float:
    """Pide un número decimal (acepta coma como separador)."""
    while True:
        crudo = console.pregunta(mensaje).replace(",", ".")
        try:
            valor = float(crudo)
        except ValueError:
            console.aviso("Valor inválido, introduce un número (por ejemplo 123.45).")
            continue
        if minimo is not None and valor < minimo:
            console.aviso(f"El valor debe ser mayor o igual que {minimo:g}.")
            continue
        return valor


def pedir_entero(mensaje: str, minimo: int | None = None) -> int:
    """Pide un número entero con validación opcional de mínimo."""
    while True:
        crudo = console.pregunta(mensaje)
        try:
            valor = int(crudo)
        except ValueError:
            console.aviso("Valor inválido, introduce un número entero.")
            continue
        if minimo is not None and valor < minimo:
            console.aviso(f"El valor debe ser mayor o igual que {minimo}.")
            continue
        return valor
