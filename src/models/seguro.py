#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, DateTime, Integer, Boolean, DECIMAL, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class Seguro(Base):
    """Insurance product model."""
    
    __tablename__ = "seguros"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    tipo: Mapped[Optional[str]] = mapped_column(String(100))
    empresa_id: Mapped[Optional[int]] = mapped_column(ForeignKey("empresas.id", ondelete="SET NULL"))
    prima_base: Mapped[Optional[float]] = mapped_column(DECIMAL(15, 2))
    comision_porcentaje: Mapped[Optional[float]] = mapped_column(DECIMAL(5, 2))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    # Relationships
    empresa: Mapped[Optional["Empresa"]] = relationship("Empresa", back_populates="seguros")
    
    def __repr__(self) -> str:
        return f"<Seguro(id={self.id}, nombre='{self.nombre}')>"
