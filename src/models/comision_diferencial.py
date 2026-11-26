#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    String,
    DateTime,
    Integer,
    DECIMAL,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class ComisionDiferencial(Base):
    """Differential commission paid to an advisor up the recruitment chain."""

    __tablename__ = "comisiones_diferenciales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venta_id: Mapped[int] = mapped_column(
        ForeignKey("ventas.id", ondelete="CASCADE"), nullable=False
    )
    asesor_id: Mapped[int] = mapped_column(
        ForeignKey("vendedores.id", ondelete="RESTRICT"), nullable=False
    )
    asesor_inferior_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vendedores.id", ondelete="SET NULL"), nullable=True
    )
    nivel_asesor: Mapped[str] = mapped_column(String(20), nullable=False)
    nivel_inferior: Mapped[str] = mapped_column(String(20), nullable=False)
    porcentaje_nivel: Mapped[float] = mapped_column(DECIMAL(5, 2), nullable=False)
    porcentaje_inferior: Mapped[float] = mapped_column(DECIMAL(5, 2), nullable=False)
    porcentaje_diferencial: Mapped[float] = mapped_column(
        DECIMAL(7, 4), nullable=False
    )
    monto: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    venta: Mapped["Venta"] = relationship("Venta", back_populates="diferenciales")
    asesor: Mapped["Vendedor"] = relationship(
        "Vendedor", foreign_keys=[asesor_id]
    )
    asesor_inferior: Mapped[Optional["Vendedor"]] = relationship(
        "Vendedor", foreign_keys=[asesor_inferior_id]
    )

    __table_args__ = (
        UniqueConstraint(
            "venta_id",
            "asesor_id",
            name="uq_comisiones_diferenciales_venta_asesor",
        ),
        CheckConstraint("monto > 0", name="check_diferencial_monto_positivo"),
        CheckConstraint(
            "porcentaje_diferencial > 0",
            name="check_diferencial_porcentaje_positivo",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ComisionDiferencial(id={self.id}, venta_id={self.venta_id}, "
            f"asesor_id={self.asesor_id}, monto={self.monto})>"
        )
