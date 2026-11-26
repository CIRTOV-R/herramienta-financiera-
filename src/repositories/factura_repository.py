#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from repositories.base_repository import BaseRepository
from models.factura import Factura


class FacturaRepository(BaseRepository[Factura]):
    """Repository for Factura model."""

    def __init__(self, session: Session):
        super().__init__(session, Factura)

    def get_by_fecha_range(self, fecha_inicio: date, fecha_fin: date) -> List[Factura]:
        """Get invoices in date range."""
        stmt = (
            select(Factura)
            .where(Factura.fecha_factura.between(fecha_inicio, fecha_fin))
            .order_by(Factura.fecha_factura.desc())
        )
        return list(self.session.scalars(stmt))

    def get_recent(self, limit: int = 50) -> List[Factura]:
        """Get most recent invoices."""
        stmt = (
            select(Factura)
            .options(joinedload(Factura.detalles))
            .order_by(Factura.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(stmt))
