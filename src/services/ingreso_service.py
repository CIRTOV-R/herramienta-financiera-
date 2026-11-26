#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import Optional, List

from models.ingreso import Ingreso
from repositories.ingreso_repository import IngresoRepository
from services.database import db_service
from core.exceptions import InvalidDataError


class IngresoService:
    """Business logic for incomes."""

    def registrar_ingreso(
        self,
        concepto: str,
        monto: float,
        fecha: Optional[date] = None,
        tipo: str = "otro",
        metodo_pago: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
    ) -> Ingreso:
        """Register a new income."""
        if not concepto or not concepto.strip():
            raise InvalidDataError("El concepto es obligatorio")
        if monto <= 0:
            raise InvalidDataError("El monto debe ser mayor a 0")

        with db_service.session_scope() as session:
            ingreso = Ingreso(
                tipo=tipo,
                concepto=concepto.strip(),
                monto=monto,
                fecha=fecha or date.today(),
                metodo_pago=metodo_pago,
                referencia=referencia,
                observaciones=observaciones,
            )
            return IngresoRepository(session).create(ingreso)

    def listar_ingresos(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
        tipo: Optional[str] = None,
    ) -> List[Ingreso]:
        """List incomes with optional filters."""
        with db_service.session_scope() as session:
            repo = IngresoRepository(session)
            if fecha_inicio and fecha_fin:
                return repo.get_by_fecha_range(fecha_inicio, fecha_fin)
            if tipo:
                return repo.get_by_tipo(tipo)
            return repo.get_all()

    def total_ingresos(
        self,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
    ) -> float:
        """Total of incomes in period."""
        ingresos = self.listar_ingresos(fecha_inicio, fecha_fin)
        return round(sum(float(i.monto) for i in ingresos), 2)
