#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from repositories.base_repository import BaseRepository
from models.egreso import Egreso


class EgresoRepository(BaseRepository[Egreso]):
    """Repository for Egreso model."""
    
    def __init__(self, session: Session):
        super().__init__(session, Egreso)
    
    def get_by_categoria(self, categoria_id: int) -> List[Egreso]:
        """Get expenses by category."""
        stmt = select(Egreso).where(Egreso.categoria_id == categoria_id).order_by(Egreso.fecha.desc())
        return list(self.session.scalars(stmt))
    
    def get_by_fecha_range(self, fecha_inicio: date, fecha_fin: date) -> List[Egreso]:
        """Get expenses in date range."""
        stmt = select(Egreso).where(
            Egreso.fecha.between(fecha_inicio, fecha_fin)
        ).order_by(Egreso.fecha.desc())
        return list(self.session.scalars(stmt))

    def get_filtered(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
        categoria_id: Optional[int] = None,
    ) -> List[Egreso]:
        """Get expenses combining date and category filters, newest first."""
        stmt = (
            select(Egreso)
            .options(joinedload(Egreso.categoria))
            .order_by(Egreso.fecha.desc(), Egreso.created_at.desc(), Egreso.id.desc())
        )
        if fecha_inicio is not None:
            stmt = stmt.where(Egreso.fecha >= fecha_inicio)
        if fecha_fin is not None:
            stmt = stmt.where(Egreso.fecha <= fecha_fin)
        if categoria_id is not None:
            stmt = stmt.where(Egreso.categoria_id == categoria_id)
        return list(self.session.scalars(stmt).unique())
