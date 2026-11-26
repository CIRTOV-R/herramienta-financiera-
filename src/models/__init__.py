#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


from models.empresa import Empresa  # noqa: E402,F401
from models.seguro import Seguro  # noqa: E402,F401
from models.vendedor import Vendedor, NIVELES_ASESOR  # noqa: E402,F401
from models.historial_cambio_nivel import HistorialCambioNivel  # noqa: E402,F401
from models.producto_financiero import (  # noqa: E402,F401
    ProductoFinanciero,
    COMPANIAS_ASEGURADORAS_PREDEFINIDAS,
)
from models.venta import Venta  # noqa: E402,F401
from models.comision_diferencial import ComisionDiferencial  # noqa: E402,F401
from models.ingreso import Ingreso  # noqa: E402,F401
from models.categoria_egreso import CategoriaEgreso  # noqa: E402,F401
from models.egreso import Egreso  # noqa: E402,F401
from models.factura import Factura  # noqa: E402,F401
from models.factura_detalle import FacturaDetalle  # noqa: E402,F401

__all__ = [
    "Base",
    "Empresa",
    "Seguro",
    "Vendedor",
    "NIVELES_ASESOR",
    "HistorialCambioNivel",
    "ProductoFinanciero",
    "COMPANIAS_ASEGURADORAS_PREDEFINIDAS",
    "Venta",
    "ComisionDiferencial",
    "Ingreso",
    "CategoriaEgreso",
    "Egreso",
    "Factura",
    "FacturaDetalle",
]
