#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from repositories.base_repository import BaseRepository
from models.seguro import Seguro


class SeguroRepository(BaseRepository[Seguro]):
    """Repository for Seguro model."""

    def __init__(self, session: Session):
        super().__init__(session, Seguro)

    def get_actives(self) -> List[Seguro]:
        """Get only active insurance products."""
        stmt = (
            select(Seguro)
            .where(Seguro.activo.is_(True))
            .order_by(Seguro.nombre)
        )
        return list(self.session.scalars(stmt))

    def get_all_with_empresa(self) -> List[Seguro]:
        """Get all insurance products with company loaded."""
        stmt = select(Seguro).options(joinedload(Seguro.empresa)).order_by(Seguro.nombre)
        return list(self.session.scalars(stmt))

    def get_by_codigo(self, codigo: str) -> Seguro | None:
        """Get insurance product by code."""
        stmt = select(Seguro).where(Seguro.codigo == codigo)
        return self.session.scalar(stmt)
