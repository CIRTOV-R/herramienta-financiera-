#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import select

from models.historial_cambio_nivel import HistorialCambioNivel
from repositories.base_repository import BaseRepository


class HistorialCambioNivelRepository(BaseRepository[HistorialCambioNivel]):
    """Repository for HistorialCambioNivel model."""

    def __init__(self, session):
        super().__init__(session, HistorialCambioNivel)

    def get_by_asesor(self, asesor_id: int) -> List[HistorialCambioNivel]:
        stmt = (
            select(HistorialCambioNivel)
            .where(HistorialCambioNivel.asesor_id == asesor_id)
            .order_by(HistorialCambioNivel.fecha_hora.desc())
        )
        return list(self.session.scalars(stmt))

    def get_all_ordered(self) -> List[HistorialCambioNivel]:
        stmt = select(HistorialCambioNivel).order_by(
            HistorialCambioNivel.fecha_hora.desc()
        )
        return list(self.session.scalars(stmt))
