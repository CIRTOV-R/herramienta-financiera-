#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from typing import List, Optional

from models.vendedor import Vendedor, NIVELES_ASESOR
from models.historial_cambio_nivel import HistorialCambioNivel
from repositories.vendedor_repository import VendedorRepository
from repositories.historial_cambio_nivel_repository import HistorialCambioNivelRepository
from services.database import db_service
from core.exceptions import InvalidDataError


class VendedorService:
    """Business logic for sellers/advisors."""

    def registrar_vendedor(
        self,
        nombre: str,
        apellido: str,
        email: str | None = None,
        telefono: str | None = None,
        nivel: str = "Bronce",
        asesor_superior_id: int | None = None,
    ) -> Vendedor:
        """Register a new seller/advisor with level and optional sponsor."""
        if not nombre or not nombre.strip():
            raise InvalidDataError("El nombre es obligatorio")
        if not apellido or not apellido.strip():
            raise InvalidDataError("El apellido es obligatorio")
        if nivel not in NIVELES_ASESOR:
            raise InvalidDataError(
                f"Nivel inválido. Use uno de: {', '.join(NIVELES_ASESOR.keys())}"
            )

        porcentaje_nivel = float(NIVELES_ASESOR[nivel])

        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            if asesor_superior_id is not None:
                superior = repo.get_by_id(asesor_superior_id)
                if superior is None:
                    raise InvalidDataError(
                        f"Asesor superior no encontrado: {asesor_superior_id}"
                    )

            vendedor = Vendedor(
                nombre=nombre.strip(),
                apellido=apellido.strip(),
                email=email.strip() if email and email.strip() else None,
                telefono=telefono.strip() if telefono and telefono.strip() else None,
                nivel=nivel,
                porcentaje_nivel=porcentaje_nivel,
                asesor_superior_id=asesor_superior_id,
                activo=True,
            )
            return repo.create(vendedor)

    def listar_vendedores(self, solo_activos: bool = False) -> List[Vendedor]:
        """List sellers."""
        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            if solo_activos:
                return repo.get_actives()
            return repo.get_with_nivel()

    def desactivar_vendedor(self, vendedor_id: int) -> None:
        """Deactivate a seller."""
        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            vendedor = repo.get_by_id(vendedor_id)
            if vendedor is None:
                raise InvalidDataError(f"Vendedor no encontrado: {vendedor_id}")
            vendedor.activo = False
            repo.update(vendedor)

    def activar_vendedor(self, vendedor_id: int) -> None:
        """Activate a seller."""
        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            vendedor = repo.get_by_id(vendedor_id)
            if vendedor is None:
                raise InvalidDataError(f"Vendedor no encontrado: {vendedor_id}")
            vendedor.activo = True
            repo.update(vendedor)

    def cambiar_superior(
        self, asesor_id: int, nuevo_superior_id: int | None
    ) -> Vendedor:
        """Assign or clear the sponsor of an advisor, rejecting cycles."""
        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            asesor = repo.get_by_id(asesor_id)
            if asesor is None:
                raise InvalidDataError(f"Asesor no encontrado: {asesor_id}")

            if nuevo_superior_id is not None:
                if nuevo_superior_id == asesor_id:
                    raise InvalidDataError("Un asesor no puede ser su propio superior")
                superior = repo.get_by_id(nuevo_superior_id)
                if superior is None:
                    raise InvalidDataError(
                        f"Asesor superior no encontrado: {nuevo_superior_id}"
                    )

                actual = superior
                vistos = set()
                while actual is not None and actual.id not in vistos:
                    if actual.id == asesor_id:
                        raise InvalidDataError(
                            "El cambio crearía un ciclo en la red de reclutamiento"
                        )
                    vistos.add(actual.id)
                    if actual.asesor_superior_id is None:
                        break
                    actual = repo.get_by_id(actual.asesor_superior_id)

            asesor.asesor_superior_id = nuevo_superior_id
            repo.update(asesor)
            return asesor

    def obtener_cadena_superiores(self, asesor_id: int) -> List[Vendedor]:
        """Get the sponsor chain from immediate superior to root."""
        with db_service.session_scope() as session:
            return VendedorRepository(session).get_cadena_superiores(asesor_id)

    def cambiar_nivel(
        self,
        asesor_id: int,
        nuevo_nivel: str,
        motivo: str | None = None,
    ) -> Vendedor:
        """Change advisor level and record history."""
        if nuevo_nivel not in NIVELES_ASESOR:
            raise InvalidDataError(
                f"Nivel inválido. Use uno de: {', '.join(NIVELES_ASESOR.keys())}"
            )

        nuevo_porcentaje = float(NIVELES_ASESOR[nuevo_nivel])

        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            vendedor = repo.get_by_id(asesor_id)
            if vendedor is None:
                raise InvalidDataError(f"Asesor no encontrado: {asesor_id}")

            nivel_anterior = vendedor.nivel
            porcentaje_anterior = float(vendedor.porcentaje_nivel)

            if nivel_anterior == nuevo_nivel:
                raise InvalidDataError("El asesor ya tiene ese nivel")

            historial_repo = HistorialCambioNivelRepository(session)
            historial_repo.create(
                HistorialCambioNivel(
                    asesor_id=asesor_id,
                    nivel_anterior=nivel_anterior,
                    porcentaje_anterior=porcentaje_anterior,
                    nivel_nuevo=nuevo_nivel,
                    porcentaje_nuevo=nuevo_porcentaje,
                    motivo=motivo.strip() if motivo and motivo.strip() else None,
                    fecha_hora=datetime.now(timezone.utc),
                )
            )

            vendedor.nivel = nuevo_nivel
            vendedor.porcentaje_nivel = nuevo_porcentaje
            repo.update(vendedor)
            session.flush()
            session.refresh(vendedor)
            return vendedor

    def obtener_historial(self, asesor_id: int | None = None) -> List[HistorialCambioNivel]:
        """Get level change history."""
        with db_service.session_scope() as session:
            repo = HistorialCambioNivelRepository(session)
            if asesor_id is not None:
                return repo.get_by_asesor(asesor_id)
            return repo.get_all_ordered()
