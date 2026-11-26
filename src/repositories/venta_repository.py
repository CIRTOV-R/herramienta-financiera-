#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from repositories.base_repository import BaseRepository
from models.venta import Venta
from models.comision_diferencial import ComisionDiferencial


class VentaRepository(BaseRepository[Venta]):
    """Repository for Venta model."""
    
    def __init__(self, session: Session):
        super().__init__(session, Venta)
    
    def get_by_vendedor(self, vendedor_id: int) -> List[Venta]:
        """Get all sales by seller."""
        stmt = select(Venta).where(Venta.vendedor_id == vendedor_id).order_by(Venta.fecha_venta.desc())
        return list(self.session.scalars(stmt))
    
    def get_by_fecha_range(self, fecha_inicio: date, fecha_fin: date) -> List[Venta]:
        """Get sales in date range."""
        stmt = select(Venta).where(
            Venta.fecha_venta.between(fecha_inicio, fecha_fin)
        ).order_by(Venta.fecha_venta.desc())
        return list(self.session.scalars(stmt))

    def get_filtered(
        self,
        vendedor_id: Optional[int] = None,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
    ) -> List[Venta]:
        """Get sales combining advisor and date filters."""
        stmt = (
            select(Venta)
            .options(
                joinedload(Venta.vendedor),
                joinedload(Venta.producto_financiero),
            )
            .order_by(Venta.fecha_venta.desc(), Venta.id.desc())
        )
        if vendedor_id is not None:
            stmt = stmt.where(Venta.vendedor_id == vendedor_id)
        if fecha_inicio is not None:
            stmt = stmt.where(Venta.fecha_venta >= fecha_inicio)
        if fecha_fin is not None:
            stmt = stmt.where(Venta.fecha_venta <= fecha_fin)
        return list(self.session.scalars(stmt).unique())

    def get_by_ids(self, ids: List[int]) -> List[Venta]:
        """Get sales by a collection of ids with their relations loaded."""
        if not ids:
            return []
        stmt = (
            select(Venta)
            .options(
                joinedload(Venta.vendedor),
                joinedload(Venta.producto_financiero),
            )
            .where(Venta.id.in_(ids))
        )
        return list(self.session.scalars(stmt).unique())

    def get_with_relations(self, id: int) -> Optional[Venta]:
        """Get sale with related entities."""
        stmt = select(Venta).options(
            joinedload(Venta.vendedor),
            joinedload(Venta.seguro),
            joinedload(Venta.producto_financiero),
        ).where(Venta.id == id)
        return self.session.scalar(stmt)

    def add_diferenciales(
        self, diferenciales: List[ComisionDiferencial]
    ) -> List[ComisionDiferencial]:
        """Persist differential commissions linked to a sale."""
        self.session.add_all(diferenciales)
        self.session.flush()
        return diferenciales

    def get_diferenciales(self, venta_id: int) -> List[ComisionDiferencial]:
        """Get differential commissions for a sale."""
        stmt = (
            select(ComisionDiferencial)
            .where(ComisionDiferencial.venta_id == venta_id)
            .order_by(ComisionDiferencial.id)
        )
        return list(self.session.scalars(stmt))
