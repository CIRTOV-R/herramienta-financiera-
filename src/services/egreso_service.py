#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import Optional, List

from models.egreso import Egreso
from repositories.egreso_repository import EgresoRepository
from repositories.categoria_egreso_repository import CategoriaEgresoRepository
from services.database import db_service
from core.exceptions import InvalidDataError


class EgresoService:
    """Business logic for expenses."""

    def registrar_egreso(
        self,
        concepto: str,
        monto: float,
        categoria_id: Optional[int] = None,
        fecha: Optional[date] = None,
        metodo_pago: Optional[str] = None,
        proveedor: Optional[str] = None,
        numero_factura: Optional[str] = None,
        comprobante_path: Optional[str] = None,
        observaciones: Optional[str] = None,
    ) -> Egreso:
        """Register a new expense."""
        if not concepto or not concepto.strip():
            raise InvalidDataError("El concepto es obligatorio")
        if monto <= 0:
            raise InvalidDataError("El monto debe ser mayor a 0")

        with db_service.session_scope() as session:
            if categoria_id is not None:
                categoria = CategoriaEgresoRepository(session).get_by_id(categoria_id)
                if categoria is None:
                    raise InvalidDataError(f"Categoría no encontrada: {categoria_id}")

            egreso = Egreso(
                categoria_id=categoria_id,
                concepto=concepto.strip(),
                monto=monto,
                fecha=fecha or date.today(),
                metodo_pago=metodo_pago,
                proveedor=proveedor,
                numero_factura=numero_factura,
                comprobante_path=comprobante_path,
                observaciones=observaciones,
            )
            return EgresoRepository(session).create(egreso)

    def listar_egresos(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
        categoria_id: Optional[int] = None,
    ) -> List[Egreso]:
        """List expenses with optional filters."""
        with db_service.session_scope() as session:
            repo = EgresoRepository(session)
            if fecha_inicio and fecha_fin:
                return repo.get_by_fecha_range(fecha_inicio, fecha_fin)
            if categoria_id is not None:
                return repo.get_by_categoria(categoria_id)
            return repo.get_all()

    def contar_egresos(self) -> int:
        """Count total expenses."""
        with db_service.session_scope() as session:
            return EgresoRepository(session).count()

    def total_egresos(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
    ) -> float:
        """Total of expenses in period."""
        egresos = self.listar_egresos(fecha_inicio, fecha_fin)
        return round(sum(float(e.monto) for e in egresos), 2)

    def obtener_categorias(self) -> List:
        """Get all expense categories."""
        with db_service.session_scope() as session:
            return CategoriaEgresoRepository(session).get_all_ordered()
