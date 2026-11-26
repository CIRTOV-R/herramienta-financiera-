#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database import db_service
from services.empresa_service import EmpresaService
from services.pdf_service import ComisionPDFService
from core.exceptions import InvalidDataError


@pytest.fixture
def sqlite_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/pdf.db")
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


def _venta_data(**kwargs):
    data = {
        "venta_id": 1,
        "fecha": date(2026, 11, 7),
        "numero_poliza": "POL-123456",
        "asesor_nombre": "Ana García",
        "nivel": "Oro",
        "producto": "Auto Individual",
        "compania": "Seguros Mercantil",
        "ramo_tipo": "Automóviles · Individual",
        "moneda": "USD",
        "prima_total": 36500.0,
        "prima_total_usd": 1000.0,
        "tasa_cambio": 36.5,
        "porcentaje_compania": 20.0,
        "porcentaje_nivel": 78.0,
        "porcentaje_efectivo": 15.6,
        "monto_comision": 5694.0,
        "observaciones": "Póliza de prueba",
        "diferenciales": [
            {
                "asesor_nombre": "Diana Diamante",
                "nivel": "Diamante",
                "nivel_inferior": "Oro",
                "porcentaje_diferencial": 2.0,
                "monto": 40.0,
            }
        ],
    }
    data.update(kwargs)
    return data


class TestComisionPDFService:
    def test_generar_recibo_pdf(self, sqlite_db, tmp_path):
        EmpresaService().crear_empresa(
            {
                "nombre": "Firma Corretaje Propia",
                "rfc": "J-12345678-9",
                "es_propia": True,
            }
        )
        destino = tmp_path / "recibo.pdf"

        ruta = ComisionPDFService().generar_recibo_comision_pdf(
            _venta_data(), destino
        )

        contenido = Path(ruta).read_bytes()
        assert contenido.startswith(b"%PDF")

    def test_recibo_sin_datos_rechazado(self, tmp_path):
        with pytest.raises(InvalidDataError):
            ComisionPDFService().generar_recibo_comision_pdf(
                {"fecha": date.today()}, tmp_path / "malo.pdf"
            )

    def test_recibo_sin_asesor_rechazado(self, tmp_path):
        with pytest.raises(InvalidDataError):
            ComisionPDFService().generar_recibo_comision_pdf(
                _venta_data(asesor_nombre=""), tmp_path / "malo.pdf"
            )

    def test_generar_reporte_pdf(self, sqlite_db, tmp_path):
        destino = tmp_path / "reporte.pdf"
        ventas = [
            _venta_data(),
            _venta_data(
                venta_id=2,
                numero_poliza="POL-999",
                asesor_nombre="Luis Pérez",
                nivel="Plata",
                prima_total=10000.0,
                prima_total_usd=None,
                tasa_cambio=None,
                moneda="BS",
                porcentaje_efectivo=15.0,
                monto_comision=1500.0,
                diferenciales=[],
            ),
        ]

        ruta = ComisionPDFService().generar_reporte_comisiones_pdf(
            ventas,
            {"periodo": "01/11/2026 a 07/11/2026", "asesor": "Todos"},
            destino,
        )

        contenido = Path(ruta).read_bytes()
        assert contenido.startswith(b"%PDF")

    def test_reporte_vacio_rechazado(self, tmp_path):
        with pytest.raises(InvalidDataError):
            ComisionPDFService().generar_reporte_comisiones_pdf(
                [], {}, tmp_path / "vacio.pdf"
            )

    def test_reporte_item_sin_asesor_rechazado(self, tmp_path):
        with pytest.raises(InvalidDataError):
            ComisionPDFService().generar_reporte_comisiones_pdf(
                [{"monto_comision": 10}], {}, tmp_path / "malo.pdf"
            )
