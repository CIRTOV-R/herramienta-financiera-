#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database import db_service
from services.egreso_service import EgresoService
from services.ingreso_service import IngresoService
from services.producto_financiero_service import ProductoFinancieroService
from services.reporte_service import (
    ReporteService,
    construir_buckets,
    rango_periodo,
)
from services.venta_service import VentaService
from services.vendedor_service import VendedorService


@pytest.fixture
def sqlite_db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/reportes.db")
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


def _producto(nombre: str, comision: float, ramo: str = "Automóviles"):
    return ProductoFinancieroService().registrar_producto(
        compania_aseguradora="Seguros Mercantil",
        ramo=ramo,
        tipo="Individual",
        comision_compania=comision,
        nombre_producto=nombre,
    )


def _venta(vendedor_id, producto_id, prima, fecha):
    return VentaService().registrar_venta_por_producto_financiero(
        vendedor_id=vendedor_id,
        producto_financiero_id=producto_id,
        prima_total=prima,
        fecha_venta=fecha,
    )


class TestPeriodos:
    def test_rango_semanal_empieza_el_lunes(self):
        inicio, fin = rango_periodo("semanal", date(2026, 11, 8))
        assert inicio == date(2026, 11, 2)
        assert fin == date(2026, 11, 8)

        buckets = construir_buckets("semanal", date(2026, 11, 8))
        assert len(buckets) == 7
        assert buckets[0]["label"] == "Lun 02"
        assert buckets[-1]["label"] == "Dom 08"

    def test_rango_mensual_y_anual(self):
        inicio, fin = rango_periodo("mensual", date(2026, 11, 8))
        assert inicio == date(2026, 11, 1)
        assert fin == date(2026, 11, 8)
        assert len(construir_buckets("mensual", date(2026, 11, 8))) == 8

        inicio, fin = rango_periodo("anual", date(2026, 11, 8))
        assert inicio == date(2026, 1, 1)
        monthly = construir_buckets("anual", date(2026, 11, 8))
        assert len(monthly) == 11
        assert monthly[0]["label"] == "Ene"
        assert monthly[-1]["label"] == "Nov"


class TestReporteGeneral:
    def test_resumen_une_ingresos_egresos_y_productos(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor(
            "Ana", "García", nivel="Oro"
        )
        auto = _producto("Auto", 20.0, ramo="Automóviles")
        vida = _producto("Vida", 10.0, ramo="Vida")
        _venta(vendedor.id, auto.id, 10000, date(2026, 11, 2))
        _venta(vendedor.id, vida.id, 5000, date(2026, 11, 3))
        IngresoService().registrar_ingreso(
            "Ajuste manual",
            100,
            fecha=date(2026, 11, 4),
            tipo="otro",
        )
        EgresoService().registrar_egreso(
            "Papelería", 500, fecha=date(2026, 11, 5)
        )

        data = ReporteService().resumen_general(
            "mensual", tasa=36.5, hoy=date(2026, 11, 8)
        )

        assert data["total_ingresos_bs"] == 2050.0
        assert data["total_egresos_bs"] == 500.0
        assert data["utilidad_bs"] == 1550.0
        assert data["utilidad_usd"] == round(1550 / 36.5, 2)
        assert data["total_ventas_bs"] == 15000.0
        assert data["top_producto"]["producto"] == "Auto"
        assert data["bottom_producto"]["producto"] == "Vida"
        assert len(data["productos"]) == 2
        assert sum(data["ingresos_series"]) == 2050.0

    def test_ingresos_detallan_asesor_producto_y_usd(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor(
            "Luis", "Pérez", nivel="Plata"
        )
        producto = _producto("Auto", 20.0)
        _venta(vendedor.id, producto.id, 10000, date(2026, 11, 2))

        data = ReporteService().listar_ingresos(
            "mensual", tasa=36.5, hoy=date(2026, 11, 8)
        )

        assert data["count"] == 1
        row = data["rows"][0]
        assert row["tipo"] == "Comisión directa"
        assert row["vendido_por"] == "Luis Pérez"
        assert "Seguros Mercantil" in row["producto"]
        assert row["monto_bs"] == 1500.0
        assert row["monto_usd"] == round(1500 / 36.5, 2)
        assert data["total_usd"] == round(1500 / 36.5, 2)

    def test_egresos_incluyen_categoria_y_usd(self, sqlite_db):
        EgresoService().registrar_egreso(
            "Gasolina", 800, fecha=date(2026, 11, 5)
        )

        data = ReporteService().listar_egresos(
            "mensual", tasa=36.5, hoy=date(2026, 11, 8)
        )

        assert data["count"] == 1
        assert data["total_bs"] == 800.0
        assert data["total_usd"] == round(800 / 36.5, 2)
        assert data["rows"][0]["categoria"] == "Sin categoría"


class TestReporteAsesor:
    def test_metricas_historicas_y_mejor_mes(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor(
            "María", "Salinas", nivel="Diamante"
        )
        auto = _producto("Auto", 20.0)
        vida = _producto("Vida", 10.0, ramo="Vida")
        _venta(vendedor.id, auto.id, 10000, date(2025, 6, 10))
        _venta(vendedor.id, vida.id, 2000, date(2025, 6, 12))
        _venta(vendedor.id, auto.id, 15000, date(2025, 7, 1))

        data = ReporteService().metricas_asesor(
            vendedor.id, "anual", tasa=36.5, hoy=date(2026, 11, 8)
        )

        assert data["cantidad_ventas"] == 3
        assert data["total_bs"] == 27000.0
        assert data["top_producto"]["producto"] == "Auto"
        assert data["mejor_mes"]["label"] == "Jul 2025"
        assert data["mejor_mes"]["prima_bs"] == 15000.0
        assert data["ventas"][0]["producto"] == "Auto"

    def test_tasa_de_referencia_usa_la_ultima_venta(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor(
            "Ana", "García", nivel="Oro"
        )
        producto = _producto("Auto", 20.0)
        VentaService().registrar_venta_por_producto_financiero(
            vendedor_id=vendedor.id,
            producto_financiero_id=producto.id,
            prima_total=0,
            moneda="USD",
            prima_total_usd=1000,
            tasa_cambio=36.5,
            fecha_venta=date(2026, 11, 1),
        )
        assert ReporteService().obtener_tasa_referencia() == 36.5
