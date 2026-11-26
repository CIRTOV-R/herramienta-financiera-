#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, DateTime, Integer, DECIMAL, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class FacturaDetalle(Base):
    """Invoice detail model."""
    
    __tablename__ = "factura_detalles"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    factura_id: Mapped[int] = mapped_column(ForeignKey("facturas.id", ondelete="CASCADE"), nullable=False)
    descripcion: Mapped[Optional[str]] = mapped_column(String(300))
    cantidad: Mapped[Optional[float]] = mapped_column(DECIMAL(10, 2))
    precio_unitario: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    importe: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    
    # Relationships
    factura: Mapped["Factura"] = relationship("Factura", back_populates="detalles")
    
    def __repr__(self) -> str:
        return f"<FacturaDetalle(id={self.id}, desc='{self.descripcion}')>"
