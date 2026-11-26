#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aggregations and read-only queries for the Reports section.

The service joins incomes, expenses and sales so the UI can render a single
consistent picture: money in, money out, and what each advisor sold.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from models.venta import Venta
from models.vendedor import Vendedor
from repositories.egreso_repository import EgresoRepository
from repositories.ingreso_repository import IngresoRepository
from repositories.venta_repository import VentaRepository
from repositories.vendedor_repository import VendedorRepository
from services.database import db_service


PERIODOS = {
    "semanal": "Semanal",
    "mensual": "Mensual",
    "anual": "Anual",
}

MESES_ABREV = [
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]

DIAS_ABREV = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

TIPO_INGRESO = {
    "comision": "Comisión directa",
    "comision_diferencial": "Diferencial de red",
    "venta": "Venta",
    "otro": "Ingreso manual",
}


def rango_periodo(periodo: str, hoy: Optional[date] = None) -> tuple[date, date]:
    """Return the start and end date of the current weekly/monthly/annual view."""
    hoy = hoy or date.today()
    if periodo == "semanal":
        inicio = hoy - timedelta(days=hoy.weekday())
    elif periodo == "anual":
        inicio = date(hoy.year, 1, 1)
    else:
        inicio = hoy.replace(day=1)
    return inicio, hoy


def construir_buckets(periodo: str, hoy: Optional[date] = None) -> list[dict]:
    """Build the time buckets used by the charts.

    - weekly: one bucket per day, Monday through today.
    - monthly: one bucket per day, from the 1st through today.
    - annual: one bucket per month, January through the current month.
    """
    hoy = hoy or date.today()
    inicio, fin = rango_periodo(periodo, hoy)
    buckets: list[dict] = []

    if periodo in ("semanal", "mensual"):
        actual = inicio
        while actual <= fin:
            if periodo == "semanal":
                etiqueta = f"{DIAS_ABREV[actual.weekday()]} {actual.day:02d}"
            else:
                etiqueta = f"{actual.day:02d}"
            buckets.append(
                {"label": etiqueta, "inicio": actual, "fin": actual}
            )
            actual += timedelta(days=1)
        return buckets

    for mes in range(1, fin.month + 1):
        bucket_inicio = date(fin.year, mes, 1)
        if mes == 12:
            bucket_fin = date(fin.year, 12, 31)
        else:
            bucket_fin = date(fin.year, mes + 1, 1) - timedelta(days=1)
        buckets.append(
            {
                "label": MESES_ABREV[mes - 1],
                "inicio": bucket_inicio,
                "fin": bucket_fin,
            }
        )
    return buckets


class ReporteService:
    """Read-only business logic for the Reports module."""

    # ------------------------------------------------------------------ rates
    def obtener_tasa_referencia(self) -> Optional[float]:
        """Use the most recent exchange rate stored on a sale, if any."""
        with db_service.session_scope() as session:
            ventas = VentaRepository(session).get_filtered()
            for venta in ventas:
                if venta.tasa_cambio is not None:
                    tasa = float(venta.tasa_cambio)
                    if tasa > 0:
                        return tasa
        return None

    # --------------------------------------------------------------- advisors
    def listar_vendedores(self) -> list[Vendedor]:
        with db_service.session_scope() as session:
            return VendedorRepository(session).get_with_nivel()

    # --------------------------------------------------------------- helpers
    @staticmethod
    def _hora(value) -> str:
        if not isinstance(value, datetime):
            return "—"
        try:
            value = value.astimezone()
        except Exception:
            pass
        return value.strftime("%H:%M")

    @staticmethod
    def _fecha(value) -> str:
        if not isinstance(value, date):
            return "—"
        return value.strftime("%d/%m/%Y")

    @staticmethod
    def _bucket_index(buckets: list[dict], value: date) -> Optional[int]:
        for index, bucket in enumerate(buckets):
            if bucket["inicio"] <= value <= bucket["fin"]:
                return index
        return None

    @staticmethod
    def _producto_info(venta: Venta) -> dict:
        producto = venta.producto_financiero
        if producto is None:
            return {
                "key": "sin-producto",
                "producto": "Sin producto",
                "compania": "—",
                "nombre_largo": "Sin producto",
            }
        corto = producto.nombre_producto or " · ".join(
            value for value in (producto.ramo, producto.tipo) if value
        )
        corto = corto or f"Producto #{producto.id}"
        return {
            "key": f"producto-{producto.id}",
            "producto": corto,
            "compania": producto.compania_aseguradora or "—",
            "nombre_largo": f"{producto.compania_aseguradora or '—'} · {corto}",
        }

    @staticmethod
    def _venta_usd(venta: Venta, tasa: Optional[float]) -> Optional[float]:
        if venta.prima_total_usd is not None:
            return round(float(venta.prima_total_usd), 2)
        prima = float(venta.prima_total or 0)
        rate = float(venta.tasa_cambio) if venta.tasa_cambio else tasa
        if rate and rate > 0:
            return round(prima / rate, 2)
        return None

    @staticmethod
    def _monto_usd(
        monto_bs: float, venta: Optional[Venta], tasa: Optional[float]
    ) -> Optional[float]:
        rate = None
        if venta is not None and venta.tasa_cambio:
            rate = float(venta.tasa_cambio)
        elif tasa:
            rate = float(tasa)
        if rate and rate > 0:
            return round(monto_bs / rate, 2)
        return None

    def _agregar_productos(
        self, ventas: list[Venta], tasa: Optional[float]
    ) -> list[dict]:
        agrupado: dict[str, dict] = {}
        for venta in ventas:
            info = self._producto_info(venta)
            entry = agrupado.setdefault(
                info["key"],
                {
                    "key": info["key"],
                    "producto": info["producto"],
                    "compania": info["compania"],
                    "nombre_largo": info["nombre_largo"],
                    "unidades": 0,
                    "prima_bs": 0.0,
                    "prima_usd": 0.0,
                    "comision_bs": 0.0,
                    "_usd_known": False,
                },
            )
            entry["unidades"] += 1
            entry["prima_bs"] += float(venta.prima_total or 0)
            entry["comision_bs"] += float(
                venta.monto_comision_asesor
                or venta.monto_comision
                or 0
            )
            usd = self._venta_usd(venta, tasa)
            if usd is not None:
                entry["prima_usd"] += usd
                entry["_usd_known"] = True

        resultado = []
        for entry in agrupado.values():
            entry["prima_bs"] = round(entry["prima_bs"], 2)
            entry["prima_usd"] = (
                round(entry["prima_usd"], 2) if entry.pop("_usd_known") else None
            )
            entry["comision_bs"] = round(entry["comision_bs"], 2)
            resultado.append(entry)
        resultado.sort(key=lambda item: item["prima_bs"], reverse=True)
        return resultado

    # --------------------------------------------------------------- incomes
    def listar_ingresos(
        self,
        periodo: str,
        tasa: Optional[float] = None,
        hoy: Optional[date] = None,
    ) -> dict:
        inicio, fin = rango_periodo(periodo, hoy)
        buckets = construir_buckets(periodo, hoy)

        with db_service.session_scope() as session:
            ingresos = IngresoRepository(session).get_filtered(inicio, fin)
            venta_ids = sorted(
                {item.origen_id for item in ingresos if item.origen_id}
            )
            ventas = {
                venta.id: venta
                for venta in VentaRepository(session).get_by_ids(venta_ids)
            }

            rows: list[dict] = []
            series = [0.0 for _ in buckets]
            total_bs = 0.0
            total_usd = 0.0
            usd_conocido = False

            for ingreso in ingresos:
                monto_bs = float(ingreso.monto or 0)
                venta = ventas.get(ingreso.origen_id)
                monto_usd = self._monto_usd(monto_bs, venta, tasa)
                producto = self._producto_info(venta) if venta else None
                origen = TIPO_INGRESO.get(ingreso.tipo, ingreso.tipo)
                if venta is not None:
                    origen = f"{origen} · venta #{venta.id}"
                referencia = (
                    ingreso.referencia
                    or (venta.numero_poliza if venta else None)
                    or "—"
                )
                rows.append(
                    {
                        "fecha": ingreso.fecha,
                        "fecha_str": self._fecha(ingreso.fecha),
                        "hora": self._hora(ingreso.created_at),
                        "tipo": TIPO_INGRESO.get(ingreso.tipo, ingreso.tipo),
                        "concepto": ingreso.concepto,
                        "vendido_por": (
                            venta.vendedor.nombre_completo
                            if venta is not None and venta.vendedor is not None
                            else "—"
                        ),
                        "producto": (
                            producto["nombre_largo"] if producto else "—"
                        ),
                        "origen": origen,
                        "referencia": referencia,
                        "monto_bs": round(monto_bs, 2),
                        "monto_usd": monto_usd,
                    }
                )
                total_bs += monto_bs
                if monto_usd is not None:
                    total_usd += monto_usd
                    usd_conocido = True
                index = self._bucket_index(buckets, ingreso.fecha)
                if index is not None:
                    series[index] += monto_bs

            return {
                "rows": rows,
                "labels": [bucket["label"] for bucket in buckets],
                "values": [round(value, 2) for value in series],
                "total_bs": round(total_bs, 2),
                "total_usd": round(total_usd, 2) if usd_conocido else None,
                "count": len(rows),
                "desde": inicio,
                "hasta": fin,
            }

    # --------------------------------------------------------------- expenses
    def listar_egresos(
        self,
        periodo: str,
        tasa: Optional[float] = None,
        hoy: Optional[date] = None,
    ) -> dict:
        inicio, fin = rango_periodo(periodo, hoy)
        buckets = construir_buckets(periodo, hoy)

        with db_service.session_scope() as session:
            egresos = EgresoRepository(session).get_filtered(inicio, fin)

            rows: list[dict] = []
            series = [0.0 for _ in buckets]
            total_bs = 0.0
            total_usd = 0.0
            usd_conocido = False

            for egreso in egresos:
                monto_bs = float(egreso.monto or 0)
                monto_usd = self._monto_usd(monto_bs, None, tasa)
                categoria = (
                    egreso.categoria.nombre
                    if egreso.categoria is not None
                    else "Sin categoría"
                )
                rows.append(
                    {
                        "fecha": egreso.fecha,
                        "fecha_str": self._fecha(egreso.fecha),
                        "hora": self._hora(egreso.created_at),
                        "concepto": egreso.concepto,
                        "categoria": categoria,
                        "proveedor": egreso.proveedor or "—",
                        "metodo": egreso.metodo_pago or "—",
                        "referencia": egreso.numero_factura or "—",
                        "monto_bs": round(monto_bs, 2),
                        "monto_usd": monto_usd,
                    }
                )
                total_bs += monto_bs
                if monto_usd is not None:
                    total_usd += monto_usd
                    usd_conocido = True
                index = self._bucket_index(buckets, egreso.fecha)
                if index is not None:
                    series[index] += monto_bs

            return {
                "rows": rows,
                "labels": [bucket["label"] for bucket in buckets],
                "values": [round(value, 2) for value in series],
                "total_bs": round(total_bs, 2),
                "total_usd": round(total_usd, 2) if usd_conocido else None,
                "count": len(rows),
                "desde": inicio,
                "hasta": fin,
            }

    # ---------------------------------------------------------------- general
    def resumen_general(
        self,
        periodo: str,
        tasa: Optional[float] = None,
        hoy: Optional[date] = None,
    ) -> dict:
        inicio, fin = rango_periodo(periodo, hoy)
        buckets = construir_buckets(periodo, hoy)

        with db_service.session_scope() as session:
            ingresos = IngresoRepository(session).get_filtered(inicio, fin)
            egresos = EgresoRepository(session).get_filtered(inicio, fin)
            ventas_rango = VentaRepository(session).get_filtered(
                None, inicio, fin
            )

            venta_ids = sorted(
                {item.origen_id for item in ingresos if item.origen_id}
            )
            ventas_ingreso = {
                venta.id: venta
                for venta in VentaRepository(session).get_by_ids(venta_ids)
            }

            ingresos_series = [0.0 for _ in buckets]
            egresos_series = [0.0 for _ in buckets]
            total_ingresos_bs = 0.0
            total_ingresos_usd = 0.0
            ingresos_usd_conocido = False

            for ingreso in ingresos:
                monto = float(ingreso.monto or 0)
                total_ingresos_bs += monto
                usd = self._monto_usd(
                    monto, ventas_ingreso.get(ingreso.origen_id), tasa
                )
                if usd is not None:
                    total_ingresos_usd += usd
                    ingresos_usd_conocido = True
                index = self._bucket_index(buckets, ingreso.fecha)
                if index is not None:
                    ingresos_series[index] += monto

            total_egresos_bs = 0.0
            total_egresos_usd = 0.0
            egresos_usd_conocido = False
            for egreso in egresos:
                monto = float(egreso.monto or 0)
                total_egresos_bs += monto
                usd = self._monto_usd(monto, None, tasa)
                if usd is not None:
                    total_egresos_usd += usd
                    egresos_usd_conocido = True
                index = self._bucket_index(buckets, egreso.fecha)
                if index is not None:
                    egresos_series[index] += monto

            productos = self._agregar_productos(ventas_rango, tasa)
            total_ventas_usd = 0.0
            ventas_usd_conocido = False
            for producto in productos:
                if producto["prima_usd"] is not None:
                    total_ventas_usd += producto["prima_usd"]
                    ventas_usd_conocido = True

            top_producto = productos[0] if productos else None
            bottom_producto = productos[-1] if len(productos) > 1 else None
            utilidad = total_ingresos_bs - total_egresos_bs

            return {
                "labels": [bucket["label"] for bucket in buckets],
                "ingresos_series": [
                    round(value, 2) for value in ingresos_series
                ],
                "egresos_series": [
                    round(value, 2) for value in egresos_series
                ],
                "neto_series": [
                    round(income - expense, 2)
                    for income, expense in zip(
                        ingresos_series, egresos_series
                    )
                ],
                "total_ingresos_bs": round(total_ingresos_bs, 2),
                "total_ingresos_usd": (
                    round(total_ingresos_usd, 2)
                    if ingresos_usd_conocido
                    else None
                ),
                "total_egresos_bs": round(total_egresos_bs, 2),
                "total_egresos_usd": (
                    round(total_egresos_usd, 2)
                    if egresos_usd_conocido
                    else None
                ),
                "utilidad_bs": round(utilidad, 2),
                "utilidad_usd": (
                    round(utilidad / tasa, 2) if tasa and tasa > 0 else None
                ),
                "productos": productos,
                "top_producto": top_producto,
                "bottom_producto": bottom_producto,
                "total_ventas_bs": round(
                    sum(item["prima_bs"] for item in productos), 2
                ),
                "total_ventas_usd": (
                    round(total_ventas_usd, 2)
                    if ventas_usd_conocido
                    else None
                ),
                "desde": inicio,
                "hasta": fin,
            }

    # ----------------------------------------------------------------- advisor
    def metricas_asesor(
        self,
        vendedor_id: int,
        periodo: str,
        tasa: Optional[float] = None,
        hoy: Optional[date] = None,
    ) -> dict:
        inicio, fin = rango_periodo(periodo, hoy)
        buckets = construir_buckets(periodo, hoy)

        with db_service.session_scope() as session:
            vendedor = VendedorRepository(session).get_by_id(vendedor_id)
            if vendedor is None:
                return {}

            ventas = VentaRepository(session).get_filtered(
                vendedor_id=vendedor_id
            )
            productos = self._agregar_productos(ventas, tasa)

            total_bs = 0.0
            total_usd = 0.0
            total_comision = 0.0
            usd_conocido = False
            meses: dict[tuple[int, int], dict] = {}

            for venta in ventas:
                prima = float(venta.prima_total or 0)
                total_bs += prima
                total_comision += float(
                    venta.monto_comision_asesor
                    or venta.monto_comision
                    or 0
                )
                usd = self._venta_usd(venta, tasa)
                if usd is not None:
                    total_usd += usd
                    usd_conocido = True

                fecha = venta.fecha_venta
                key = (fecha.year, fecha.month)
                mes = meses.setdefault(
                    key,
                    {
                        "label": f"{MESES_ABREV[fecha.month - 1]} {fecha.year}",
                        "anio": fecha.year,
                        "mes": fecha.month,
                        "prima_bs": 0.0,
                        "unidades": 0,
                    },
                )
                mes["prima_bs"] += prima
                mes["unidades"] += 1

            mejor_mes = None
            if meses:
                mejor_mes = max(
                    meses.values(), key=lambda item: item["prima_bs"]
                )
                mejor_mes = {
                    **mejor_mes,
                    "prima_bs": round(mejor_mes["prima_bs"], 2),
                }

            series = [0.0 for _ in buckets]
            for venta in ventas:
                index = self._bucket_index(buckets, venta.fecha_venta)
                if index is not None:
                    series[index] += float(venta.prima_total or 0)

            filas = []
            for venta in ventas:
                info = self._producto_info(venta)
                filas.append(
                    {
                        "fecha_str": self._fecha(venta.fecha_venta),
                        "hora": self._hora(venta.created_at),
                        "producto": info["producto"],
                        "compania": info["compania"],
                        "poliza": venta.numero_poliza or "—",
                        "prima_bs": round(float(venta.prima_total or 0), 2),
                        "prima_usd": self._venta_usd(venta, tasa),
                        "comision_bs": round(
                            float(
                                venta.monto_comision_asesor
                                or venta.monto_comision
                                or 0
                            ),
                            2,
                        ),
                    }
                )

            return {
                "vendedor": vendedor,
                "productos": productos,
                "top_producto": productos[0] if productos else None,
                "mejor_mes": mejor_mes,
                "ventas": filas,
                "cantidad_ventas": len(filas),
                "total_bs": round(total_bs, 2),
                "total_usd": round(total_usd, 2) if usd_conocido else None,
                "total_comision_bs": round(total_comision, 2),
                "labels": [bucket["label"] for bucket in buckets],
                "values": [round(value, 2) for value in series],
                "desde": inicio,
                "hasta": fin,
            }
