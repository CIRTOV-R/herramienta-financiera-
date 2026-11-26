#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, DateTime, Integer, Boolean, DECIMAL, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


NIVELES_ASESOR = {
    "Bronce": 70.0,
    "Plata": 75.0,
    "Oro": 78.0,
    "Diamante": 80.0,
}


class Vendedor(Base):
    """Seller model."""

    __tablename__ = "vendedores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100))
    telefono: Mapped[Optional[str]] = mapped_column(String(20))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    nivel: Mapped[str] = mapped_column(String(20), nullable=False, default="Bronce")
    porcentaje_nivel: Mapped[float] = mapped_column(
        DECIMAL(5, 2), nullable=False, default=70.0
    )
    asesor_superior_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vendedores.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    ventas: Mapped[List["Venta"]] = relationship(
        "Venta", back_populates="vendedor", cascade="all, delete-orphan"
    )
    asesor_superior: Mapped[Optional["Vendedor"]] = relationship(
        "Vendedor",
        back_populates="asesorados",
        remote_side=[id],
        foreign_keys=[asesor_superior_id],
    )
    asesorados: Mapped[List["Vendedor"]] = relationship(
        "Vendedor",
        back_populates="asesor_superior",
        foreign_keys=[asesor_superior_id],
    )
    historial_cambios_nivel: Mapped[List["HistorialCambioNivel"]] = relationship(
        "HistorialCambioNivel",
        back_populates="vendedor",
        cascade="all, delete-orphan",
    )

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombre} {self.apellido}"

    def __repr__(self) -> str:
        return f"<Vendedor(id={self.id}, nombre='{self.nombre_completo}', nivel='{self.nivel}')>"
