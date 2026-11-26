#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, date, timezone
from typing import Optional

from sqlalchemy import String, DateTime, Integer, DECIMAL, ForeignKey, Date, Text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class Egreso(Base):
    """Expense model."""
    
    __tablename__ = "egresos"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    categoria_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categorias_egreso.id", ondelete="SET NULL"))
    concepto: Mapped[str] = mapped_column(String(200), nullable=False)
    monto: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    metodo_pago: Mapped[Optional[str]] = mapped_column(String(50))
    proveedor: Mapped[Optional[str]] = mapped_column(String(200))
    numero_factura: Mapped[Optional[str]] = mapped_column(String(100))
    comprobante_path: Mapped[Optional[str]] = mapped_column(String(500))
    observaciones: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    
    __table_args__ = (
        CheckConstraint("monto > 0", name="check_egreso_monto_positivo"),
    )
    
    # Relationships
    categoria: Mapped[Optional["CategoriaEgreso"]] = relationship("CategoriaEgreso", back_populates="egresos")
    
    def __repr__(self) -> str:
        return f"<Egreso(id={self.id}, concepto='{self.concepto}', monto={self.monto})>"
