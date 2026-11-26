#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, date, timezone
from typing import Optional, List

from sqlalchemy import String, DateTime, Integer, DECIMAL, ForeignKey, Date, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class Venta(Base):
    """Sale model."""

    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendedor_id: Mapped[int] = mapped_column(
        ForeignKey("vendedores.id", ondelete="RESTRICT"), nullable=False
    )
    seguro_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("seguros.id", ondelete="RESTRICT"), nullable=True
    )
    producto_financiero_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("productos_financieros.id", ondelete="RESTRICT"), nullable=True
    )
    prima_total: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    prima_total_usd: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    moneda: Mapped[str] = mapped_column(
        String(3), nullable=False, default="BS", server_default="BS"
    )
    tasa_cambio: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 4))
    monto_venta: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    porcentaje_comision_compania: Mapped[Optional[float]] = mapped_column(DECIMAL(5, 2))
    nivel_asesor_nombre: Mapped[Optional[str]] = mapped_column(String(20))
    porcentaje_nivel_asesor: Mapped[Optional[float]] = mapped_column(DECIMAL(5, 2))
    porcentaje_efectivo_asesor: Mapped[Optional[float]] = mapped_column(DECIMAL(7, 4))
    porcentaje_comision: Mapped[float] = mapped_column(DECIMAL(7, 4), nullable=False)
    monto_comision: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    monto_comision_asesor: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    fecha_venta: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    numero_poliza: Mapped[Optional[str]] = mapped_column(String(100))
    observaciones: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    vendedor: Mapped["Vendedor"] = relationship("Vendedor", back_populates="ventas")
    seguro: Mapped[Optional["Seguro"]] = relationship("Seguro")
    producto_financiero: Mapped[Optional["ProductoFinanciero"]] = relationship(
        "ProductoFinanciero", back_populates="ventas"
    )
    diferenciales: Mapped[List["ComisionDiferencial"]] = relationship(
        "ComisionDiferencial",
        back_populates="venta",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Venta(id={self.id}, prima_total={self.prima_total}, "
            f"comision_asesor={self.monto_comision_asesor or self.monto_comision})>"
        )
