#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import Optional, List

from sqlalchemy import select, and_

from models.vendedor import Vendedor, NIVELES_ASESOR
from models.historial_cambio_nivel import HistorialCambioNivel
from repositories.base_repository import BaseRepository


class VendedorRepository(BaseRepository[Vendedor]):
    """Repository for Vendedor model."""

    def __init__(self, session):
        super().__init__(session, Vendedor)

    def get_actives(self) -> List[Vendedor]:
        stmt = select(Vendedor).where(Vendedor.activo == True).order_by(
            Vendedor.apellido, Vendedor.nombre
        )
        return list(self.session.scalars(stmt))

    def get_by_nombre(self, nombre: str) -> List[Vendedor]:
        stmt = select(Vendedor).where(
            and_(Vendedor.nombre.ilike(f"%{nombre}%"), Vendedor.activo == True)
        )
        return list(self.session.scalars(stmt))

    def get_with_nivel(self) -> List[Vendedor]:
        stmt = select(Vendedor).order_by(Vendedor.apellido, Vendedor.nombre)
        return list(self.session.scalars(stmt))

    def get_asesorados(self, asesor_id: int) -> List[Vendedor]:
        """Get direct recruits of an advisor."""
        stmt = (
            select(Vendedor)
            .where(Vendedor.asesor_superior_id == asesor_id)
            .order_by(Vendedor.apellido, Vendedor.nombre)
        )
        return list(self.session.scalars(stmt))

    def get_cadena_superiores(self, asesor_id: int) -> List[Vendedor]:
        """Return the recruitment chain from the immediate superior to the root."""
        cadena: List[Vendedor] = []
        vistos = {asesor_id}
        actual = self.get_by_id(asesor_id)
        if actual is None:
            return cadena

        while actual.asesor_superior_id is not None:
            superior_id = actual.asesor_superior_id
            if superior_id in vistos:
                break
            superior = self.get_by_id(superior_id)
            if superior is None:
                break
            cadena.append(superior)
            vistos.add(superior.id)
            actual = superior

        return cadena
