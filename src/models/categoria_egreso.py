#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import List

from sqlalchemy import String, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class CategoriaEgreso(Base):
    """Expense category model."""
    
    __tablename__ = "categorias_egreso"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    descripcion: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    
    # Relationships
    egresos: Mapped[List["Egreso"]] = relationship(
        "Egreso", back_populates="categoria", cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<CategoriaEgreso(id={self.id}, nombre='{self.nombre}')>"
