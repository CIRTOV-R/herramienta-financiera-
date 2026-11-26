#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List

from models.seguro import Seguro
from repositories.seguro_repository import SeguroRepository
from services.database import db_service
from core.exceptions import InvalidDataError


class SeguroService:
    """Business logic for insurance catalog."""

    def registrar_seguro(
        self,
        nombre: str,
        codigo: Optional[str] = None,
        tipo: Optional[str] = None,
        empresa_id: Optional[int] = None,
        prima_base: Optional[float] = None,
        comision_porcentaje: Optional[float] = None,
    ) -> Seguro:
        """Register a new insurance product."""
        if not nombre or not nombre.strip():
            raise InvalidDataError("El nombre es obligatorio")

        with db_service.session_scope() as session:
            repo = SeguroRepository(session)
            if codigo:
                existing = repo.get_by_codigo(codigo.strip())
                if existing:
                    raise InvalidDataError(f"Ya existe un seguro con código: {codigo}")

            seguro = Seguro(
                nombre=nombre.strip(),
                codigo=codigo.strip() if codigo else None,
                tipo=tipo,
                empresa_id=empresa_id,
                prima_base=prima_base,
                comision_porcentaje=comision_porcentaje,
            )
            return repo.create(seguro)

    def listar_seguros(self, solo_activos: bool = False) -> List[Seguro]:
        """List insurance products."""
        with db_service.session_scope() as session:
            repo = SeguroRepository(session)
            if solo_activos:
                return repo.get_actives()
            return repo.get_all_with_empresa()

    def desactivar_seguro(self, seguro_id: int) -> None:
        """Deactivate an insurance product."""
        with db_service.session_scope() as session:
            repo = SeguroRepository(session)
            seguro = repo.get_by_id(seguro_id)
            if seguro is None:
                raise InvalidDataError(f"Seguro no encontrado: {seguro_id}")
            seguro.activo = False
            repo.update(seguro)

    def activar_seguro(self, seguro_id: int) -> None:
        """Activate an insurance product."""
        with db_service.session_scope() as session:
            repo = SeguroRepository(session)
            seguro = repo.get_by_id(seguro_id)
            if seguro is None:
                raise InvalidDataError(f"Seguro no encontrado: {seguro_id}")
            seguro.activo = True
            repo.update(seguro)
