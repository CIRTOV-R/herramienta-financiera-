#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database import db_service
from services.empresa_service import EmpresaService
from services.seguro_service import SeguroService
from core.exceptions import InvalidDataError


@pytest.fixture
def sqlite_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/empresas.db")
    session_factory = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )

    old_engine = db_service._engine
    old_factory = db_service._session_factory
    db_service._engine = engine
    db_service._session_factory = session_factory

    db_service.initialize_schema()

    yield db_service

    db_service._engine = old_engine
    db_service._session_factory = old_factory


def _empresa(nombre="Seguros Mercantil", rfc="J-12345678-9", **kwargs):
    data = {
        "nombre": nombre,
        "rfc": rfc,
        "telefono": "0212-5555555",
        "email": "contacto@empresa.com",
        "direccion": "Caracas",
    }
    data.update(kwargs)
    return data


class TestEmpresaService:
    def test_crear_y_listar_activas(self, sqlite_db):
        service = EmpresaService()
        empresa = service.crear_empresa(_empresa())

        assert empresa.id is not None
        assert empresa.activo is True
        assert empresa.es_propia is False

        activas = service.obtener_empresas_activas()
        assert [e.nombre for e in activas] == ["Seguros Mercantil"]

    def test_nombre_duplicado_rechazado(self, sqlite_db):
        service = EmpresaService()
        service.crear_empresa(_empresa())

        with pytest.raises(InvalidDataError):
            service.crear_empresa(_empresa(rfc="J-99999999-9"))

    def test_rif_obligatorio_y_valido(self, sqlite_db):
        service = EmpresaService()

        with pytest.raises(InvalidDataError):
            service.crear_empresa(_empresa(rfc=""))
        with pytest.raises(InvalidDataError):
            service.crear_empresa(_empresa(nombre="Otra", rfc="X"))

    def test_firma_propia_es_unica(self, sqlite_db):
        service = EmpresaService()
        primera = service.crear_empresa(
            _empresa(nombre="Firma Uno", rfc="J-11111111-1", es_propia=True)
        )
        segunda = service.crear_empresa(
            _empresa(nombre="Firma Dos", rfc="J-22222222-2", es_propia=True)
        )

        firma = service.obtener_datos_firma_propia()
        assert firma is not None
        assert firma.id == segunda.id

        empresas = {e.id: e for e in service.listar_empresas()}
        assert empresas[primera.id].es_propia is False
        assert empresas[segunda.id].es_propia is True

    def test_actualizar_y_desactivar(self, sqlite_db):
        service = EmpresaService()
        empresa = service.crear_empresa(_empresa())

        actualizada = service.actualizar_empresa(
            empresa.id,
            {
                "nombre": "Seguros Mercantil Actualizada",
                "telefono": "0414-1234567",
                "activo": False,
            },
        )
        assert actualizada.nombre == "Seguros Mercantil Actualizada"
        assert actualizada.telefono == "0414-1234567"
        assert actualizada.activo is False
        assert service.obtener_empresas_activas() == []

        service.activar_empresa(empresa.id)
        assert len(service.obtener_empresas_activas()) == 1

    def test_busqueda_por_nombre(self, sqlite_db):
        service = EmpresaService()
        service.crear_empresa(_empresa(nombre="Estar Seguros", rfc="J-33333333-3"))
        service.crear_empresa(_empresa(nombre="MAPFRE", rfc="J-44444444-4"))

        resultados = service.listar_empresas(busqueda="map")
        assert [e.nombre for e in resultados] == ["MAPFRE"]

    def test_no_elimina_empresa_con_seguros(self, sqlite_db):
        service = EmpresaService()
        empresa = service.crear_empresa(_empresa())
        SeguroService().registrar_seguro(
            "Seguro Vida", codigo="VIDA-EMP", empresa_id=empresa.id
        )

        with pytest.raises(InvalidDataError):
            service.eliminar_empresa(empresa.id)

    def test_elimina_empresa_sin_seguros(self, sqlite_db):
        service = EmpresaService()
        empresa = service.crear_empresa(_empresa())

        service.eliminar_empresa(empresa.id)
        assert service.listar_empresas() == []
