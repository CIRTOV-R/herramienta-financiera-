#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session

from repositories.base_repository import BaseRepository
from models.categoria_egreso import CategoriaEgreso


class CategoriaEgresoRepository(BaseRepository[CategoriaEgreso]):
    """Repository for CategoriaEgreso model."""

    def __init__(self, session: Session):
        super().__init__(session, CategoriaEgreso)

    def get_all_ordered(self) -> List[CategoriaEgreso]:
        """Get all categories ordered by name."""
        stmt = select(CategoriaEgreso).order_by(CategoriaEgreso.nombre)
        return list(self.session.scalars(stmt))
