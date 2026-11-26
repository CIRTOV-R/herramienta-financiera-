#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, date, timezone
from typing import Optional, List

from sqlalchemy import String, DateTime, Integer, Boolean, DECIMAL, ForeignKey, Date, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class Factura(Base):
    """Invoice model (from OCR processing)."""
    
    __tablename__ = "facturas"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ruta_imagen: Mapped[Optional[str]] = mapped_column(String(500))
    monto_total: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    iva: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    exento: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    base_imponible: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    empresa_emisora: Mapped[Optional[str]] = mapped_column(String(200))
    fecha_factura: Mapped[Optional[date]] = mapped_column(Date)
    numero_factura: Mapped[Optional[str]] = mapped_column(String(100))
    rfc_emisor: Mapped[Optional[str]] = mapped_column(String(20))
    conceptos_extraidos: Mapped[Optional[str]] = mapped_column(Text)
    confianza_ocr: Mapped[Optional[float]] = mapped_column(DECIMAL(5, 2))
    usuario_editado: Mapped[bool] = mapped_column(Boolean, default=False)
    egreso_id: Mapped[Optional[int]] = mapped_column(ForeignKey("egresos.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    # Relationships
    detalles: Mapped[List["FacturaDetalle"]] = relationship(
        "FacturaDetalle", back_populates="factura", cascade="all, delete-orphan"
    )
    egreso: Mapped[Optional["Egreso"]] = relationship("Egreso")
    
    def __repr__(self) -> str:
        return f"<Factura(id={self.id}, empresa='{self.empresa_emisora}', total={self.monto_total})>"
