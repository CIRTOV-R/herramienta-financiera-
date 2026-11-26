#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date
from typing import Optional

from models.venta import Venta
from models.vendedor import Vendedor
from models.comision_diferencial import ComisionDiferencial
from models.ingreso import Ingreso
from models.producto_financiero import ProductoFinanciero
from repositories.venta_repository import VentaRepository
from repositories.vendedor_repository import VendedorRepository
from repositories.producto_financiero_repository import ProductoFinancieroRepository
from services.database import db_service
from core.exceptions import InvalidDataError


def calcular_diferenciales_cadena(
    asesor: Vendedor,
    superiores: list[Vendedor],
    prima_total: float,
    comision_compania: float,
) -> list[dict]:
    """Calculate differential commissions along an ascending sponsor chain.

    Each link compares the superior's level percentage with the level of the
    advisor immediately below. Non-positive differences are skipped so nobody
    receives a negative or zero differential.
    """
    referencia = asesor
    diferenciales: list[dict] = []

    for superior in superiores:
        porcentaje_nivel = float(superior.porcentaje_nivel or 0)
        porcentaje_inferior = float(referencia.porcentaje_nivel or 0)
        diferencia = round(porcentaje_nivel - porcentaje_inferior, 4)

        if diferencia > 0:
            porcentaje_efectivo = round(
                comision_compania * diferencia / 100.0, 4
            )
            monto = round(prima_total * porcentaje_efectivo / 100.0, 2)
            if monto > 0:
                diferenciales.append(
                    {
                        "asesor_superior": superior,
                        "asesor_inferior": referencia,
                        "nivel_asesor": superior.nivel,
                        "nivel_inferior": referencia.nivel,
                        "porcentaje_nivel": porcentaje_nivel,
                        "porcentaje_inferior": porcentaje_inferior,
                        "porcentaje_diferencial": diferencia,
                        "porcentaje_efectivo": porcentaje_efectivo,
                        "monto": monto,
                    }
                )

        referencia = superior

    return diferenciales


class VentaService:
    """Business logic for sales and commissions."""

    def registrar_venta(
        self,
        vendedor_id: int,
        seguro_id: int,
        monto_venta: float,
        porcentaje_comision: float,
        fecha_venta: Optional[date] = None,
        numero_poliza: Optional[str] = None,
        observaciones: Optional[str] = None,
    ) -> Venta:
        """Register a sale and automatically create income records."""
        return self.registrar_venta_por_producto_financiero(
            vendedor_id=vendedor_id,
            producto_financiero_id=None,
            prima_total=float(monto_venta),
            fecha_venta=fecha_venta,
            numero_poliza=numero_poliza,
            observaciones=observaciones,
        )

    def registrar_venta_por_producto_financiero(
        self,
        vendedor_id: int,
        producto_financiero_id: int | None,
        prima_total: float,
        moneda: str = "BS",
        prima_total_usd: Optional[float] = None,
        tasa_cambio: Optional[float] = None,
        fecha_venta: Optional[date] = None,
        numero_poliza: Optional[str] = None,
        observaciones: Optional[str] = None,
    ) -> Venta:
        """Register a sale using Producto Financiero + asesor level.

        When ``moneda`` is ``USD``, ``prima_total`` is derived from
        ``prima_total_usd * tasa_cambio`` so commissions are always calculated
        on the Bs.S equivalent.
        """
        moneda = (moneda or "BS").upper()
        if moneda not in ("BS", "USD"):
            raise InvalidDataError("La moneda debe ser Bs.S o USD")

        if moneda == "USD":
            try:
                prima_total_usd = float(prima_total_usd)
            except (TypeError, ValueError) as exc:
                raise InvalidDataError("La Prima Total en USD debe ser numérica") from exc
            if prima_total_usd <= 0:
                raise InvalidDataError("La Prima Total en USD debe ser mayor a 0")
            try:
                tasa_cambio = float(tasa_cambio)
            except (TypeError, ValueError) as exc:
                raise InvalidDataError("La tasa del día debe ser numérica") from exc
            if tasa_cambio <= 0:
                raise InvalidDataError("La tasa del día debe ser mayor a 0")
            prima_total = round(prima_total_usd * tasa_cambio, 2)
        else:
            try:
                prima_total = float(prima_total)
            except (TypeError, ValueError) as exc:
                raise InvalidDataError("La Prima Total debe ser numérica") from exc
            if prima_total <= 0:
                raise InvalidDataError("La Prima Total debe ser mayor a 0")
            prima_total_usd = None
            if tasa_cambio is not None:
                try:
                    tasa_cambio = float(tasa_cambio)
                except (TypeError, ValueError) as exc:
                    raise InvalidDataError("La tasa del día debe ser numérica") from exc
                if tasa_cambio <= 0:
                    raise InvalidDataError("La tasa del día debe ser mayor a 0")

        with db_service.session_scope() as session:
            vendedor = VendedorRepository(session).get_by_id(vendedor_id)
            if vendedor is None:
                raise InvalidDataError(f"Asesor/Vendedor no encontrado: {vendedor_id}")
            if not vendedor.activo:
                raise InvalidDataError("El asesor seleccionado no está activo")

            producto = None
            if producto_financiero_id is not None:
                producto = ProductoFinancieroRepository(session).get_by_id(
                    producto_financiero_id
                )
                if producto is None:
                    raise InvalidDataError(
                        f"Producto financiero no encontrado: {producto_financiero_id}"
                    )
                if not producto.activo:
                    raise InvalidDataError(
                        "El producto financiero seleccionado no está activo"
                    )
                comision_compania = float(producto.comision_compania)
            else:
                raise InvalidDataError(
                    "Debe seleccionar un Producto Financiero para calcular la comisión"
                )

            porcentaje_nivel_asesor = float(vendedor.porcentaje_nivel or 0)
            if porcentaje_nivel_asesor <= 0:
                raise InvalidDataError(
                    "El asesor debe tener un nivel asignado para calcular la comisión"
                )

            porcentaje_efectivo_asesor = round(
                comision_compania * porcentaje_nivel_asesor / 100.0, 4
            )
            monto_comision_asesor = round(
                prima_total * porcentaje_efectivo_asesor / 100.0, 2
            )

            desc_producto = []
            if producto.compania_aseguradora:
                desc_producto.append(producto.compania_aseguradora)
            if producto.ramo:
                desc_producto.append(f"Ramo: {producto.ramo}")
            if producto.tipo:
                desc_producto.append(producto.tipo)
            if producto.nombre_producto:
                desc_producto.append(producto.nombre_producto)
            desc_str = " | ".join(desc_producto)

            venta = Venta(
                vendedor_id=vendedor_id,
                seguro_id=None,
                producto_financiero_id=producto.id,
                prima_total=prima_total,
                prima_total_usd=prima_total_usd,
                moneda=moneda,
                tasa_cambio=tasa_cambio,
                monto_venta=prima_total,
                porcentaje_comision_compania=comision_compania,
                nivel_asesor_nombre=vendedor.nivel,
                porcentaje_nivel_asesor=porcentaje_nivel_asesor,
                porcentaje_efectivo_asesor=porcentaje_efectivo_asesor,
                porcentaje_comision=porcentaje_efectivo_asesor,
                monto_comision=monto_comision_asesor,
                monto_comision_asesor=monto_comision_asesor,
                fecha_venta=fecha_venta or date.today(),
                numero_poliza=numero_poliza,
                observaciones=observaciones,
            )
            VentaRepository(session).create(venta)

            session.add(
                Ingreso(
                    tipo="comision",
                    origen_id=venta.id,
                    concepto=(
                        f"Comisión asesor {vendedor.nombre_completo} - {desc_str} "
                        f"(Compañía {comision_compania}% x Nivel {vendedor.nivel} "
                        f"{porcentaje_nivel_asesor}% = {porcentaje_efectivo_asesor}%)"
                    ),
                    monto=monto_comision_asesor,
                    fecha=venta.fecha_venta,
                    referencia=numero_poliza,
                )
            )

            cadena = VendedorRepository(session).get_cadena_superiores(vendedor.id)
            diferenciales = calcular_diferenciales_cadena(
                asesor=vendedor,
                superiores=cadena,
                prima_total=prima_total,
                comision_compania=comision_compania,
            )

            if diferenciales:
                VentaRepository(session).add_diferenciales(
                    [
                        ComisionDiferencial(
                            venta_id=venta.id,
                            asesor_id=item["asesor_superior"].id,
                            asesor_inferior_id=item["asesor_inferior"].id,
                            nivel_asesor=item["nivel_asesor"],
                            nivel_inferior=item["nivel_inferior"],
                            porcentaje_nivel=item["porcentaje_nivel"],
                            porcentaje_inferior=item["porcentaje_inferior"],
                            porcentaje_diferencial=item["porcentaje_diferencial"],
                            monto=item["monto"],
                        )
                        for item in diferenciales
                    ]
                )

                for item in diferenciales:
                    superior = item["asesor_superior"]
                    inferior = item["asesor_inferior"]
                    concepto = (
                        f"Diferencial comisión {superior.nombre_completo} "
                        f"({superior.nivel} {item['porcentaje_nivel']:.2f}% - "
                        f"{inferior.nivel} {item['porcentaje_inferior']:.2f}% = "
                        f"{item['porcentaje_diferencial']:.4f}%) por venta de "
                        f"{vendedor.nombre_completo}"
                    )
                    session.add(
                        Ingreso(
                            tipo="comision_diferencial",
                            origen_id=venta.id,
                            concepto=concepto[:200],
                            monto=item["monto"],
                            fecha=venta.fecha_venta,
                            referencia=numero_poliza,
                            observaciones=(
                                f"Venta #{venta.id} · Asesor beneficiado "
                                f"{superior.id} · Asesor inferior {inferior.id}"
                            ),
                        )
                    )

            session.flush()
            session.refresh(venta)
            return venta

    def _venta_a_dict(self, venta: Venta, diferenciales=None) -> dict:
        """Convert a persisted sale into the flat data used by PDF reports."""
        vendedor = venta.vendedor
        producto = venta.producto_financiero
        ramo = producto.ramo if producto else None
        tipo = producto.tipo if producto else None
        nombre_producto = producto.nombre_producto if producto else None
        descripcion = nombre_producto or " · ".join(
            value for value in (ramo, tipo) if value
        )

        if diferenciales is None:
            diferenciales = list(venta.diferenciales or [])

        return {
            "venta_id": venta.id,
            "estado": "Registrada",
            "fecha": venta.fecha_venta,
            "numero_poliza": venta.numero_poliza,
            "asesor_id": vendedor.id if vendedor else None,
            "asesor_nombre": (
                vendedor.nombre_completo if vendedor else "—"
            ),
            "nivel": venta.nivel_asesor_nombre
            or (vendedor.nivel if vendedor else None),
            "producto": descripcion or "—",
            "compania": (
                producto.compania_aseguradora if producto else "—"
            ),
            "ramo_tipo": " · ".join(
                value for value in (ramo, tipo) if value
            )
            or "—",
            "moneda": venta.moneda or "BS",
            "prima_total": float(venta.prima_total or 0),
            "prima_total_usd": (
                float(venta.prima_total_usd)
                if venta.prima_total_usd is not None
                else None
            ),
            "tasa_cambio": (
                float(venta.tasa_cambio)
                if venta.tasa_cambio is not None
                else None
            ),
            "porcentaje_compania": (
                float(venta.porcentaje_comision_compania)
                if venta.porcentaje_comision_compania is not None
                else None
            ),
            "porcentaje_nivel": (
                float(venta.porcentaje_nivel_asesor)
                if venta.porcentaje_nivel_asesor is not None
                else None
            ),
            "porcentaje_efectivo": (
                float(venta.porcentaje_efectivo_asesor)
                if venta.porcentaje_efectivo_asesor is not None
                else None
            ),
            "monto_comision": float(
                venta.monto_comision_asesor or venta.monto_comision or 0
            ),
            "observaciones": venta.observaciones,
            "diferenciales": [
                {
                    "asesor_nombre": (
                        item.asesor.nombre_completo if item.asesor else "—"
                    ),
                    "nivel": item.nivel_asesor,
                    "nivel_inferior": item.nivel_inferior,
                    "porcentaje_nivel": float(item.porcentaje_nivel),
                    "porcentaje_inferior": float(item.porcentaje_inferior),
                    "porcentaje_diferencial": float(
                        item.porcentaje_diferencial
                    ),
                    "monto": float(item.monto),
                }
                for item in diferenciales
            ],
        }

    def preparar_datos_preview(
        self,
        vendedor: Vendedor,
        producto: ProductoFinanciero,
        prima_total: float,
        porcentaje_efectivo: float,
        monto_comision: float,
        diferenciales: list[dict],
        moneda: str = "BS",
        prima_total_usd: Optional[float] = None,
        tasa_cambio: Optional[float] = None,
        fecha_venta: Optional[date] = None,
        numero_poliza: Optional[str] = None,
        observaciones: Optional[str] = None,
    ) -> dict:
        """Build the same PDF data shape for an unsaved preview."""
        ramo = producto.ramo
        tipo = producto.tipo
        descripcion = producto.nombre_producto or " · ".join(
            value for value in (ramo, tipo) if value
        )
        return {
            "venta_id": None,
            "estado": "Vista previa (no registrada)",
            "fecha": fecha_venta or date.today(),
            "numero_poliza": numero_poliza,
            "asesor_id": vendedor.id,
            "asesor_nombre": vendedor.nombre_completo,
            "nivel": vendedor.nivel,
            "producto": descripcion or "—",
            "compania": producto.compania_aseguradora,
            "ramo_tipo": " · ".join(
                value for value in (ramo, tipo) if value
            )
            or "—",
            "moneda": moneda,
            "prima_total": float(prima_total),
            "prima_total_usd": prima_total_usd,
            "tasa_cambio": tasa_cambio,
            "porcentaje_compania": float(producto.comision_compania),
            "porcentaje_nivel": float(vendedor.porcentaje_nivel or 0),
            "porcentaje_efectivo": float(porcentaje_efectivo),
            "monto_comision": float(monto_comision),
            "observaciones": observaciones,
            "diferenciales": [
                {
                    "asesor_nombre": item["asesor_superior"].nombre_completo,
                    "nivel": item["nivel_asesor"],
                    "nivel_inferior": item["nivel_inferior"],
                    "porcentaje_nivel": float(item["porcentaje_nivel"]),
                    "porcentaje_inferior": float(item["porcentaje_inferior"]),
                    "porcentaje_diferencial": float(
                        item["porcentaje_diferencial"]
                    ),
                    "monto": float(item["monto"]),
                }
                for item in diferenciales
            ],
        }

    def obtener_datos_comision(self, venta_id: int) -> dict:
        """Load a persisted sale and prepare its receipt data."""
        with db_service.session_scope() as session:
            repo = VentaRepository(session)
            venta = repo.get_by_id(venta_id)
            if venta is None:
                raise InvalidDataError(f"Comisión no encontrada: {venta_id}")
            return self._venta_a_dict(venta, repo.get_diferenciales(venta_id))

    def listar_datos_comisiones(
        self,
        vendedor_id: Optional[int] = None,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
    ) -> list[dict]:
        """Load sales as flat dictionaries for PDF reports."""
        with db_service.session_scope() as session:
            repo = VentaRepository(session)
            ventas = repo.get_filtered(
                vendedor_id=vendedor_id,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
            )
            return [self._venta_a_dict(venta) for venta in ventas]

    def listar_ventas(
        self,
        vendedor_id: Optional[int] = None,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None,
    ) -> list:
        """List sales with optional filters."""
        with db_service.session_scope() as session:
            repo = VentaRepository(session)
            return repo.get_filtered(
                vendedor_id=vendedor_id,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
            )

    def obtener_vendedores(self, incluir_inactivos: bool = False) -> list:
        """Get sellers/advisors, optionally including inactive ones."""
        with db_service.session_scope() as session:
            repo = VendedorRepository(session)
            if incluir_inactivos:
                return repo.get_with_nivel()
            return repo.get_actives()

    def obtener_seguros(self) -> list:
        """Get active insurance products."""
        with db_service.session_scope() as session:
            from repositories.seguro_repository import SeguroRepository

            return SeguroRepository(session).get_actives()

    def obtener_productos_financieros(self) -> list:
        """Get active financial products."""
        from services.producto_financiero_service import ProductoFinancieroService

        return ProductoFinancieroService().listar_productos(solo_activos=True)
