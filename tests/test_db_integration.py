#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from services.database import db_service
from services.venta_service import VentaService
from services.ingreso_service import IngresoService
from services.egreso_service import EgresoService
from services.seguro_service import SeguroService
from services.vendedor_service import VendedorService
from services.factura_service import FacturaService
from models import Base
from models.venta import Venta
from models.comision_diferencial import ComisionDiferencial
from models.ingreso import Ingreso
from models.egreso import Egreso
from datetime import date


from services.producto_financiero_service import ProductoFinancieroService


@pytest.fixture
def sqlite_db(tmp_path):
    """Configure database service with SQLite for tests."""
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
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


class TestVentaService:
    def test_registrar_venta_crea_ingresos(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor("Ana", "García", nivel="Oro")
        prod = ProductoFinancieroService().registrar_producto(
            compania_aseguradora="Seguros Mercantil",
            ramo="Automóviles",
            tipo="Individual",
            comision_compania=20.0,
            nombre_producto="Auto Test",
        )

        venta = VentaService().registrar_venta_por_producto_financiero(
            vendedor_id=vendedor.id,
            producto_financiero_id=prod.id,
            prima_total=10000,
            fecha_venta=date(2025, 6, 1),
            numero_poliza="P-001",
        )

        # Oro 78% sobre 20% = 15.6% efectivo
        assert float(venta.porcentaje_efectivo_asesor) == 15.6
        assert float(venta.monto_comision_asesor) == 1560.0
        assert float(venta.monto_comision) == 1560.0

        # Verify income records were created
        with sqlite_db.session_scope() as session:
            ingresos = list(
                session.scalars(select(Ingreso).where(Ingreso.origen_id == venta.id))
            )
            tipos = sorted(i.tipo for i in ingresos)
            assert tipos == ["comision"]
            assert float(ingresos[0].monto) == 1560.0

    def test_registrar_venta_en_usd_guarda_tasa(self, sqlite_db):
        vendedor = VendedorService().registrar_vendedor("Ana", "García", nivel="Oro")
        prod = ProductoFinancieroService().registrar_producto(
            compania_aseguradora="Seguros Mercantil",
            ramo="Automóviles",
            tipo="Individual",
            comision_compania=20.0,
        )

        venta = VentaService().registrar_venta_por_producto_financiero(
            vendedor_id=vendedor.id,
            producto_financiero_id=prod.id,
            prima_total=0,
            moneda="USD",
            prima_total_usd=1000,
            tasa_cambio=36.5,
        )

        assert venta.moneda == "USD"
        assert float(venta.prima_total_usd) == 1000.0
        assert float(venta.tasa_cambio) == 36.5
        assert float(venta.prima_total) == 36500.0
        assert float(venta.monto_comision_asesor) == 5694.0

    def test_porcentaje_invalido_rechazado(self, sqlite_db):
        from core.exceptions import InvalidDataError

        vendedor = VendedorService().registrar_vendedor("Luis", "Pérez")
        prod = ProductoFinancieroService().registrar_producto(
            compania_aseguradora="Estar Seguros",
            ramo="Vida",
            tipo="Individual",
            comision_compania=10.0,
        )

        with pytest.raises(InvalidDataError):
            VentaService().registrar_venta_por_producto_financiero(
                vendedor_id=vendedor.id,
                producto_financiero_id=prod.id,
                prima_total=0,
            )


class TestEgresoService:
    def test_categorias_seed(self, sqlite_db):
        categorias = EgresoService().obtener_categorias()
        assert len(categorias) >= 8
        nombres = {c.nombre for c in categorias}
        assert "Oficina" in nombres
        assert "Impuestos" in nombres

    def test_registrar_y_contar(self, sqlite_db):
        svc = EgresoService()
        cats = svc.obtener_categorias()
        svc.registrar_egreso("Papelería", 250.50, categoria_id=cats[0].id)
        svc.registrar_egreso("Gasolina", 800, categoria_id=cats[1].id)
        assert svc.contar_egresos() == 2
        assert svc.total_egresos() == 1050.50

    def test_monto_negativo_rechazado(self, sqlite_db):
        from core.exceptions import InvalidDataError

        with pytest.raises(InvalidDataError):
            EgresoService().registrar_egreso("Test", -10)


class TestIngresoService:
    def test_registrar_y_listar(self, sqlite_db):
        svc = IngresoService()
        svc.registrar_ingreso("Prima anual", 5000, tipo="venta", metodo_pago="Transferencia")
        svc.registrar_ingreso("Comisión", 500, tipo="comision")
        assert len(svc.listar_ingresos()) == 2
        assert svc.total_ingresos() == 5500.0
        assert len(svc.listar_ingresos(tipo="comision")) == 1


class TestFacturaService:
    def test_guardar_factura_con_egreso(self, sqlite_db):
        svc = FacturaService()
        cats = EgresoService().obtener_categorias()
        factura = svc.guardar_factura(
            monto_total=1160.0,
            empresa_emisora="Papelería XYZ",
            fecha_factura=date(2025, 5, 10),
            iva=160.0,
            base_imponible=1000.0,
            numero_factura="F-001",
            vincular_egreso=True,
            categoria_egreso_id=cats[0].id,
        )
        assert factura.egreso_id is not None
        assert float(factura.monto_total) == 1160.0
        assert EgresoService().contar_egresos() == 1

    def test_guardar_factura_con_exento(self, sqlite_db):
        factura = FacturaService().guardar_factura(
            monto_total=1160.0,
            empresa_emisora="Papelería XYZ",
            iva=160.0,
            exento=200.0,
            base_imponible=800.0,
        )
        assert float(factura.exento) == 200.0


class TestSeguroService:
    def test_codigo_duplicado_rechazado(self, sqlite_db):
        from core.exceptions import InvalidDataError

        svc = SeguroService()
        svc.registrar_seguro("Seguro Vida", codigo="VIDA-01")
        with pytest.raises(InvalidDataError):
            svc.registrar_seguro("Otro Seguro", codigo="VIDA-01")

    def test_desactivar(self, sqlite_db):
        svc = SeguroService()
        seguro = svc.registrar_seguro("Seguro Moto")
        svc.desactivar_seguro(seguro.id)
        activos = svc.listar_seguros(solo_activos=True)
        assert all(s.id != seguro.id for s in activos)


class TestRedReclutamiento:
    def _producto(self, comision: float = 20.0):
        return ProductoFinancieroService().registrar_producto(
            compania_aseguradora="Seguros Mercantil",
            ramo="Automóviles",
            tipo="Individual",
            comision_compania=comision,
        )

    def test_cadena_diamante_oro_plata_paga_diferenciales(self, sqlite_db):
        vendedores = VendedorService()
        diamante = vendedores.registrar_vendedor(
            "Diana", "Diamante", nivel="Diamante"
        )
        oro = vendedores.registrar_vendedor(
            "Oscar", "Oro", nivel="Oro", asesor_superior_id=diamante.id
        )
        plata = vendedores.registrar_vendedor(
            "María", "Salinas", nivel="Plata", asesor_superior_id=oro.id
        )
        producto = self._producto()

        cadena = vendedores.obtener_cadena_superiores(plata.id)
        assert [v.id for v in cadena] == [oro.id, diamante.id]

        venta = VentaService().registrar_venta_por_producto_financiero(
            vendedor_id=plata.id,
            producto_financiero_id=producto.id,
            prima_total=10000,
            numero_poliza="RED-001",
        )

        with sqlite_db.session_scope() as session:
            diferenciales = list(
                session.scalars(
                    select(ComisionDiferencial)
                    .where(ComisionDiferencial.venta_id == venta.id)
                    .order_by(ComisionDiferencial.id)
                )
            )
            por_asesor = {d.asesor_id: d for d in diferenciales}

            assert len(diferenciales) == 2
            assert float(por_asesor[oro.id].porcentaje_diferencial) == 3.0
            assert float(por_asesor[oro.id].monto) == 60.0
            assert float(por_asesor[diamante.id].porcentaje_diferencial) == 2.0
            assert float(por_asesor[diamante.id].monto) == 40.0

            ingresos = list(
                session.scalars(
                    select(Ingreso).where(Ingreso.origen_id == venta.id)
                )
            )
            tipos = sorted(i.tipo for i in ingresos)
            assert tipos == ["comision", "comision_diferencial", "comision_diferencial"]
            assert round(sum(float(i.monto) for i in ingresos), 2) == 1600.0

            conceptos = " | ".join(i.concepto for i in ingresos)
            assert "Oscar Oro" in conceptos
            assert "Diana Diamante" in conceptos

    def test_niveles_iguales_no_generan_diferencial(self, sqlite_db):
        vendedores = VendedorService()
        diamante = vendedores.registrar_vendedor(
            "Diana", "Diamante", nivel="Diamante"
        )
        oro_superior = vendedores.registrar_vendedor(
            "Oscar", "Oro", nivel="Oro", asesor_superior_id=diamante.id
        )
        oro_repetido = vendedores.registrar_vendedor(
            "Olga", "Oro", nivel="Oro", asesor_superior_id=oro_superior.id
        )
        plata = vendedores.registrar_vendedor(
            "María", "Salinas", nivel="Plata", asesor_superior_id=oro_repetido.id
        )
        producto = self._producto()

        venta = VentaService().registrar_venta_por_producto_financiero(
            vendedor_id=plata.id,
            producto_financiero_id=producto.id,
            prima_total=10000,
        )

        with sqlite_db.session_scope() as session:
            diferenciales = list(
                session.scalars(
                    select(ComisionDiferencial).where(
                        ComisionDiferencial.venta_id == venta.id
                    )
                )
            )
            por_asesor = {d.asesor_id: d for d in diferenciales}

            assert oro_superior.id not in por_asesor
            assert float(por_asesor[oro_repetido.id].porcentaje_diferencial) == 3.0
            assert float(por_asesor[diamante.id].porcentaje_diferencial) == 2.0

    def test_cambio_de_superior_rechaza_ciclos(self, sqlite_db):
        from core.exceptions import InvalidDataError

        vendedores = VendedorService()
        raiz = vendedores.registrar_vendedor("Raíz", "Uno", nivel="Oro")
        hijo = vendedores.registrar_vendedor(
            "Hijo", "Dos", nivel="Plata", asesor_superior_id=raiz.id
        )

        with pytest.raises(InvalidDataError):
            vendedores.cambiar_superior(raiz.id, hijo.id)

        with pytest.raises(InvalidDataError):
            vendedores.cambiar_superior(raiz.id, raiz.id)
