#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, date, timezone
from typing import Optional

from sqlalchemy import String, DateTime, Integer, DECIMAL, Date, Text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from models import Base


class Ingreso(Base):
    """Income model."""
    
    __tablename__ = "ingresos"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 'venta', 'comision', 'comision_diferencial', 'otro'
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    origen_id: Mapped[Optional[int]] = mapped_column(Integer)
    concepto: Mapped[str] = mapped_column(String(200), nullable=False)
    monto: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    metodo_pago: Mapped[Optional[str]] = mapped_column(String(50))
    referencia: Mapped[Optional[str]] = mapped_column(String(100))
    observaciones: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    
    __table_args__ = (
        CheckConstraint("monto > 0", name="check_ingreso_monto_positivo"),
    )
    
    def __repr__(self) -> str:
        return f"<Ingreso(id={self.id}, concepto='{self.concepto}', monto={self.monto})>"
