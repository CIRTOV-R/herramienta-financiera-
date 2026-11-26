#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, DateTime, Integer, Boolean, false, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class Empresa(Base):
    """Company/Insurer model."""
    
    __tablename__ = "empresas"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    rfc: Mapped[Optional[str]] = mapped_column(String(20))
    direccion: Mapped[Optional[str]] = mapped_column(String(500))
    telefono: Mapped[Optional[str]] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(100))
    es_propia: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    activo: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    # Relationships
    seguros: Mapped[List["Seguro"]] = relationship(
        "Seguro", back_populates="empresa", cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Empresa(id={self.id}, nombre='{self.nombre}')>"
