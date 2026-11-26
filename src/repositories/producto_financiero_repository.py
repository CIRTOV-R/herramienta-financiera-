#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List

from sqlalchemy import select, and_

from models.producto_financiero import ProductoFinanciero
from repositories.base_repository import BaseRepository


class ProductoFinancieroRepository(BaseRepository[ProductoFinanciero]):
    """Repository for ProductoFinanciero model."""

    def __init__(self, session):
        super().__init__(session, ProductoFinanciero)

    def get_actives(self) -> List[ProductoFinanciero]:
        stmt = select(ProductoFinanciero).where(
            ProductoFinanciero.activo == True
        ).order_by(ProductoFinanciero.compania_aseguradora, ProductoFinanciero.ramo)
        return list(self.session.scalars(stmt))

    def get_all_ordered(self) -> List[ProductoFinanciero]:
        stmt = select(ProductoFinanciero).order_by(
            ProductoFinanciero.compania_aseguradora,
            ProductoFinanciero.ramo,
            ProductoFinanciero.nombre_producto,
        )
        return list(self.session.scalars(stmt))

    def find_duplicate(
        self,
        compania_aseguradora: str,
        ramo: str,
        tipo: str,
        nombre_producto: Optional[str],
        exclude_id: Optional[int] = None,
    ) -> Optional[ProductoFinanciero]:
        condiciones = [
            ProductoFinanciero.compania_aseguradora == compania_aseguradora,
            ProductoFinanciero.ramo == ramo,
            ProductoFinanciero.tipo == tipo,
            ProductoFinanciero.activo == True,
        ]
        if nombre_producto:
            condiciones.append(ProductoFinanciero.nombre_producto == nombre_producto)
        else:
            condiciones.append(ProductoFinanciero.nombre_producto.is_(None))
        stmt = select(ProductoFinanciero).where(and_(*condiciones))
        for item in self.session.scalars(stmt):
            if exclude_id is not None and item.id == exclude_id:
                continue
            return item
        return None
