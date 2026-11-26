#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from repositories.base_repository import BaseRepository
from models.ingreso import Ingreso


class IngresoRepository(BaseRepository[Ingreso]):
    """Repository for Ingreso model."""
    
    def __init__(self, session: Session):
        super().__init__(session, Ingreso)
    
    def get_by_tipo(self, tipo: str) -> List[Ingreso]:
        """Get incomes by type."""
        stmt = select(Ingreso).where(Ingreso.tipo == tipo).order_by(Ingreso.fecha.desc())
        return list(self.session.scalars(stmt))
    
    def get_by_fecha_range(self, fecha_inicio: date, fecha_fin: date) -> List[Ingreso]:
        """Get incomes in date range."""
        stmt = select(Ingreso).where(
            Ingreso.fecha.between(fecha_inicio, fecha_fin)
        ).order_by(Ingreso.fecha.desc())
        return list(self.session.scalars(stmt))

    def get_filtered(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
        tipo: Optional[str] = None,
    ) -> List[Ingreso]:
        """Get incomes combining date and type filters, newest first."""
        stmt = select(Ingreso).order_by(
            Ingreso.fecha.desc(), Ingreso.created_at.desc(), Ingreso.id.desc()
        )
        if fecha_inicio is not None:
            stmt = stmt.where(Ingreso.fecha >= fecha_inicio)
        if fecha_fin is not None:
            stmt = stmt.where(Ingreso.fecha <= fecha_fin)
        if tipo is not None:
            stmt = stmt.where(Ingreso.tipo == tipo)
        return list(self.session.scalars(stmt))
