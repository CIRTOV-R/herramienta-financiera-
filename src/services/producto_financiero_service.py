#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Optional

from models.producto_financiero import (
    ProductoFinanciero,
    COMPANIAS_ASEGURADORAS_PREDEFINIDAS,
)
from repositories.producto_financiero_repository import ProductoFinancieroRepository
from services.database import db_service
from core.exceptions import InvalidDataError


class ProductoFinancieroService:
    """Business logic for financial products."""

    COMPANIAS = list(COMPANIAS_ASEGURADORAS_PREDEFINIDAS)
    TIPOS = ["Individual", "Flota"]

    def registrar_producto(
        self,
        compania_aseguradora: str,
        ramo: str,
        tipo: str,
        comision_compania: float,
        nombre_producto: str | None = None,
        activo: bool = True,
    ) -> ProductoFinanciero:
        if not compania_aseguradora or not compania_aseguradora.strip():
            raise InvalidDataError("La compañía aseguradora es obligatoria")
        if not ramo or not ramo.strip():
            raise InvalidDataError("El ramo es obligatorio")
        if not tipo or not tipo.strip():
            raise InvalidDataError("El tipo es obligatorio")
        try:
            comision_compania = float(comision_compania)
        except (TypeError, ValueError) as exc:
            raise InvalidDataError("La comisión de la compañía debe ser numérica") from exc
        if comision_compania < 0 or comision_compania > 100:
            raise InvalidDataError("La comisión de la compañía debe estar entre 0 y 100")

        compania_aseguradora = compania_aseguradora.strip()
        ramo = ramo.strip()
        tipo = tipo.strip()
        nombre_producto = (
            nombre_producto.strip()
            if nombre_producto and nombre_producto.strip()
            else None
        )

        if tipo not in self.TIPOS:
            raise InvalidDataError("Tipo debe ser Individual o Flota")

        with db_service.session_scope() as session:
            repo = ProductoFinancieroRepository(session)
            dup = repo.find_duplicate(
                compania_aseguradora, ramo, tipo, nombre_producto
            )
            if dup is not None:
                raise InvalidDataError(
                    "Ya existe un producto financiero activo con la misma "
                    "compañía, ramo, tipo y nombre de producto"
                )
            producto = ProductoFinanciero(
                compania_aseguradora=compania_aseguradora,
                nombre_producto=nombre_producto,
                ramo=ramo,
                tipo=tipo,
                comision_compania=round(comision_compania, 2),
                activo=bool(activo),
            )
            return repo.create(producto)

    def listar_productos(self, solo_activos: bool = False) -> List[ProductoFinanciero]:
        with db_service.session_scope() as session:
            repo = ProductoFinancieroRepository(session)
            if solo_activos:
                return repo.get_actives()
            return repo.get_all_ordered()

    def actualizar_producto(self, producto_id: int, **kwargs) -> ProductoFinanciero:
        with db_service.session_scope() as session:
            repo = ProductoFinancieroRepository(session)
            producto = repo.get_by_id(producto_id)
            if producto is None:
                raise InvalidDataError(f"Producto financiero no encontrado: {producto_id}")

            if "compania_aseguradora" in kwargs and kwargs["compania_aseguradora"]:
                producto.compania_aseguradora = str(kwargs["compania_aseguradora"]).strip()
            if "ramo" in kwargs and kwargs["ramo"]:
                producto.ramo = str(kwargs["ramo"]).strip()
            if "tipo" in kwargs and kwargs["tipo"]:
                if str(kwargs["tipo"]).strip() not in self.TIPOS:
                    raise InvalidDataError("Tipo debe ser Individual o Flota")
                producto.tipo = str(kwargs["tipo"]).strip()
            if "nombre_producto" in kwargs:
                np = kwargs["nombre_producto"]
                producto.nombre_producto = (
                    str(np).strip() if np and str(np).strip() else None
                )
            if "comision_compania" in kwargs:
                com = float(kwargs["comision_compania"])
                if com < 0 or com > 100:
                    raise InvalidDataError("La comisión de la compañía debe estar entre 0 y 100")
                producto.comision_compania = round(com, 2)
            if "activo" in kwargs:
                producto.activo = bool(kwargs["activo"])

            dup = repo.find_duplicate(
                producto.compania_aseguradora,
                producto.ramo,
                producto.tipo,
                producto.nombre_producto,
                exclude_id=producto.id,
            )
            if dup is not None:
                raise InvalidDataError(
                    "Ya existe otro producto financiero activo con la misma "
                    "compañía, ramo, tipo y nombre de producto"
                )
            repo.update(producto)
            session.flush()
            session.refresh(producto)
            return producto

    def desactivar_producto(self, producto_id: int) -> None:
        self.actualizar_producto(producto_id, activo=False)

    def activar_producto(self, producto_id: int) -> None:
        self.actualizar_producto(producto_id, activo=True)
