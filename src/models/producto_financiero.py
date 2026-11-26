#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, DateTime, Integer, Boolean, DECIMAL, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


COMPANIAS_ASEGURADORAS_PREDEFINIDAS = [
    "Seguros Mercantil",
    "Estar Seguros",
    "Oceánica de Seguros",
    "Seguros Caracas",
    "MAPFRE",
]


class ProductoFinanciero(Base):
    """Financial product / insurance policy product with company commission."""

    __tablename__ = "productos_financieros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    compania_aseguradora: Mapped[str] = mapped_column(String(200), nullable=False)
    nombre_producto: Mapped[Optional[str]] = mapped_column(String(200))
    ramo: Mapped[str] = mapped_column(String(150), nullable=False)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    comision_compania: Mapped[float] = mapped_column(
        DECIMAL(5, 2), nullable=False
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    ventas: Mapped[List["Venta"]] = relationship(
        "Venta", back_populates="producto_financiero"
    )

    def __repr__(self) -> str:
        return (
            f"<ProductoFinanciero(id={self.id}, compania='{self.compania_aseguradora}', "
            f"ramo='{self.ramo}', tipo='{self.tipo}', comision_compania={self.comision_compania}%)>"
        )
