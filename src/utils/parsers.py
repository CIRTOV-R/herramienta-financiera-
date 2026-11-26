#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from datetime import date, datetime
from typing import Optional

from core.exceptions import InvalidDataError


def parse_monto(value: str) -> float:
    """Parse a monetary amount string to float. Accepts '1,000.50', '1.000,50', '$1000', 'Bs.S 1000'."""
    if value is None:
        raise InvalidDataError("Monto vacío")
    cleaned = re.sub(r"(?i)\busd\b", "", value.strip())
    cleaned = re.sub(r"(?i)\bbs\.?\s*s?\.?", "", cleaned)
    cleaned = cleaned.replace("$", "").replace(" ", "")
    if not cleaned:
        raise InvalidDataError("Monto vacío")
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        result = float(cleaned)
    except ValueError:
        raise InvalidDataError(f"Monto inválido: {value}")
    return result


def parse_fecha(value: str) -> date:
    """Parse date string in DD/MM/YYYY or YYYY-MM-DD format."""
    if value is None or not value.strip():
        raise InvalidDataError("Fecha vacía")
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise InvalidDataError(f"Fecha inválida: {value} (use DD/MM/AAAA o AAAA-MM-DD)")


def format_monto(value: Optional[float]) -> str:
    """Format float as Venezuelan bolivar money string."""
    if value is None:
        return "Bs.S 0.00"
    return f"Bs.S {value:,.2f}"


def parse_porcentaje(value: str) -> float:
    """Parse commission percentage, must be one of 5, 10, 15, 20."""
    try:
        pct = float(value.replace("%", "").strip())
    except (ValueError, AttributeError):
        raise InvalidDataError(f"Porcentaje inválido: {value}")
    if pct not in (5.0, 10.0, 15.0, 20.0):
        raise InvalidDataError(f"Porcentaje no permitido: {pct} (use 5, 10, 15 o 20)")
    return pct


def calcular_comision(monto: float, porcentaje: float) -> float:
    """Calculate commission from total sold amount."""
    if monto < 0:
        raise InvalidDataError("El monto no puede ser negativo")
    if porcentaje not in (5.0, 10.0, 15.0, 20.0):
        raise InvalidDataError(f"Porcentaje no permitido: {porcentaje}")
    return round(monto * porcentaje / 100, 2)
