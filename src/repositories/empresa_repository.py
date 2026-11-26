#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from repositories.base_repository import BaseRepository
from models.empresa import Empresa
from models.seguro import Seguro


class EmpresaRepository(BaseRepository[Empresa]):
    """Repository for Empresa model."""

    def __init__(self, session: Session):
        super().__init__(session, Empresa)

    def get_all_ordered(self) -> List[Empresa]:
        """Get all companies ordered by name."""
        stmt = select(Empresa).order_by(Empresa.nombre)
        return list(self.session.scalars(stmt))

    def get_actives(self) -> List[Empresa]:
        """Get only active companies ordered by name."""
        stmt = (
            select(Empresa)
            .where(Empresa.activo.is_(True))
            .order_by(Empresa.nombre)
        )
        return list(self.session.scalars(stmt))

    def get_by_nombre(self, nombre: str) -> Optional[Empresa]:
        """Get a company by exact name."""
        stmt = select(Empresa).where(Empresa.nombre == nombre)
        return self.session.scalar(stmt)

    def search(self, texto: Optional[str] = None) -> List[Empresa]:
        """List companies, optionally filtered by name."""
        stmt = select(Empresa)
        if texto and texto.strip():
            stmt = stmt.where(Empresa.nombre.ilike(f"%{texto.strip()}%"))
        stmt = stmt.order_by(Empresa.nombre)
        return list(self.session.scalars(stmt))

    def get_firma_propia(self) -> Optional[Empresa]:
        """Get the company flagged as the brokerage firm."""
        stmt = (
            select(Empresa)
            .where(Empresa.es_propia.is_(True))
            .order_by(Empresa.id)
        )
        return self.session.scalar(stmt)

    def clear_firma_propia(self, exclude_id: Optional[int] = None) -> None:
        """Unflag every other company as the brokerage firm."""
        stmt = select(Empresa).where(Empresa.es_propia.is_(True))
        if exclude_id is not None:
            stmt = stmt.where(Empresa.id != exclude_id)
        for empresa in self.session.scalars(stmt):
            empresa.es_propia = False

    def count_seguros(self, empresa_id: int) -> int:
        """Count insurance products linked to a company."""
        stmt = (
            select(func.count())
            .select_from(Seguro)
            .where(Seguro.empresa_id == empresa_id)
        )
        return self.session.scalar(stmt) or 0
