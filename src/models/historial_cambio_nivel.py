#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, DateTime, Integer, ForeignKey, DECIMAL, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class HistorialCambioNivel(Base):
    """History of advisor level changes."""

    __tablename__ = "historial_cambios_nivel"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asesor_id: Mapped[int] = mapped_column(
        ForeignKey("vendedores.id", ondelete="CASCADE"), nullable=False
    )
    nivel_anterior: Mapped[str] = mapped_column(String(20), nullable=False)
    porcentaje_anterior: Mapped[float] = mapped_column(DECIMAL(5, 2), nullable=False)
    nivel_nuevo: Mapped[str] = mapped_column(String(20), nullable=False)
    porcentaje_nuevo: Mapped[float] = mapped_column(DECIMAL(5, 2), nullable=False)
    motivo: Mapped[Optional[str]] = mapped_column(Text)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    vendedor: Mapped["Vendedor"] = relationship(
        "Vendedor", back_populates="historial_cambios_nivel"
    )

    def __repr__(self) -> str:
        return (
            f"<HistorialCambioNivel(id={self.id}, asesor_id={self.asesor_id}, "
            f"{self.nivel_anterior}->{self.nivel_nuevo})>"
        )
