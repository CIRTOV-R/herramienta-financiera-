#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from typing import List, Optional

from models.empresa import Empresa
from repositories.empresa_repository import EmpresaRepository
from services.database import db_service
from core.exceptions import InvalidDataError


RIF_PATTERN = re.compile(r"^[A-Za-z0-9.\-]{5,20}$")


class EmpresaService:
    """Business logic for insurance companies and the brokerage firm."""

    def _validar_rif(self, rif: str) -> str:
        rif = (rif or "").strip().upper()
        if not rif:
            raise InvalidDataError("El RIF / identificación fiscal es obligatorio")
        if not RIF_PATTERN.match(rif):
            raise InvalidDataError(
                "El RIF / identificación fiscal no es válido"
            )
        return rif

    def _normalizar(self, data: dict) -> dict:
        nombre = (data.get("nombre") or "").strip()
        if not nombre:
            raise InvalidDataError("El nombre / razón social es obligatorio")

        return {
            "nombre": nombre,
            "rfc": self._validar_rif(data.get("rfc") or ""),
            "telefono": (data.get("telefono") or "").strip() or None,
            "email": (data.get("email") or "").strip() or None,
            "direccion": (data.get("direccion") or "").strip() or None,
            "es_propia": bool(data.get("es_propia", False)),
            "activo": bool(data.get("activo", True)),
        }

    def crear_empresa(self, data: dict) -> Empresa:
        """Create a company after validating required fields and uniqueness."""
        valores = self._normalizar(data)

        with db_service.session_scope() as session:
            repo = EmpresaRepository(session)
            if repo.get_by_nombre(valores["nombre"]) is not None:
                raise InvalidDataError(
                    f"Ya existe una empresa con el nombre: {valores['nombre']}"
                )

            empresa = Empresa(**valores)
            repo.create(empresa)
            if empresa.es_propia:
                repo.clear_firma_propia(exclude_id=empresa.id)
            session.flush()
            session.refresh(empresa)
            return empresa

    def listar_empresas(
        self, solo_activas: bool = False, busqueda: Optional[str] = None
    ) -> List[Empresa]:
        """List companies with optional active and name filters."""
        with db_service.session_scope() as session:
            repo = EmpresaRepository(session)
            if busqueda and busqueda.strip():
                empresas = repo.search(busqueda)
                if solo_activas:
                    empresas = [e for e in empresas if e.activo]
                return empresas
            if solo_activas:
                return repo.get_actives()
            return repo.get_all_ordered()

    def obtener_empresas_activas(self) -> List[Empresa]:
        """Active insurers used to populate company combos."""
        return self.listar_empresas(solo_activas=True)

    def obtener_datos_firma_propia(self) -> Optional[Empresa]:
        """Return the company flagged as the brokerage firm, if any."""
        with db_service.session_scope() as session:
            return EmpresaRepository(session).get_firma_propia()

    def actualizar_empresa(self, empresa_id: int, data: dict) -> Empresa:
        """Update a company with partial data."""
        with db_service.session_scope() as session:
            repo = EmpresaRepository(session)
            empresa = repo.get_by_id(empresa_id)
            if empresa is None:
                raise InvalidDataError(f"Empresa no encontrada: {empresa_id}")

            if "nombre" in data:
                nombre = (data.get("nombre") or "").strip()
                if not nombre:
                    raise InvalidDataError("El nombre / razón social es obligatorio")
                existente = repo.get_by_nombre(nombre)
                if existente is not None and existente.id != empresa_id:
                    raise InvalidDataError(
                        f"Ya existe una empresa con el nombre: {nombre}"
                    )
                empresa.nombre = nombre

            if "rfc" in data:
                empresa.rfc = self._validar_rif(data.get("rfc") or "")

            if "telefono" in data:
                empresa.telefono = (
                    (data.get("telefono") or "").strip() or None
                )
            if "email" in data:
                empresa.email = (data.get("email") or "").strip() or None
            if "direccion" in data:
                empresa.direccion = (
                    (data.get("direccion") or "").strip() or None
                )
            if "activo" in data:
                empresa.activo = bool(data.get("activo"))
            if "es_propia" in data:
                empresa.es_propia = bool(data.get("es_propia"))

            repo.update(empresa)
            if empresa.es_propia:
                repo.clear_firma_propia(exclude_id=empresa.id)
            session.flush()
            session.refresh(empresa)
            return empresa

    def activar_empresa(self, empresa_id: int) -> None:
        self.actualizar_empresa(empresa_id, {"activo": True})

    def desactivar_empresa(self, empresa_id: int) -> None:
        self.actualizar_empresa(empresa_id, {"activo": False})

    def eliminar_empresa(self, empresa_id: int) -> None:
        """Delete a company only when it has no linked insurance products."""
        with db_service.session_scope() as session:
            repo = EmpresaRepository(session)
            empresa = repo.get_by_id(empresa_id)
            if empresa is None:
                raise InvalidDataError(f"Empresa no encontrada: {empresa_id}")
            if repo.count_seguros(empresa_id) > 0:
                raise InvalidDataError(
                    "La empresa tiene seguros asociados. Desactívela en lugar "
                    "de eliminarla."
                )
            repo.delete(empresa)
