#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List, Dict, Any
from datetime import date

from models.factura import Factura
from repositories.factura_repository import FacturaRepository
from services.database import db_service
from services.ocr.ocr_service import OCRService
from services.egreso_service import EgresoService
from core.exceptions import InvalidDataError, OCRProcessingError


class FacturaService:
    """Business logic for invoices and OCR processing."""

    def __init__(self):
        self._ocr = OCRService()
        self._egreso_service = EgresoService()

    def procesar_imagen(self, image_path: str) -> Dict[str, Any]:
        """Run OCR on invoice image and return parsed data."""
        return self._ocr.process_invoice(image_path)

    def guardar_factura(
        self,
        monto_total: Optional[float],
        empresa_emisora: str,
        fecha_factura: Optional[date] = None,
        iva: Optional[float] = None,
        exento: Optional[float] = None,
        base_imponible: Optional[float] = None,
        numero_factura: Optional[str] = None,
        rfc_emisor: Optional[str] = None,
        ruta_imagen: Optional[str] = None,
        usuario_editado: bool = False,
        confianza_ocr: Optional[float] = None,
        conceptos_extraidos: Optional[str] = None,
        vincular_egreso: bool = False,
        categoria_egreso_id: Optional[int] = None,
    ) -> Factura:
        """Save invoice data. Optionally create a linked expense."""
        if not empresa_emisora or not empresa_emisora.strip():
            raise InvalidDataError("La empresa emisora es obligatoria")

        with db_service.session_scope() as session:
            egreso_id = None
            if vincular_egreso and monto_total:
                from models.egreso import Egreso

                egreso = Egreso(
                    categoria_id=categoria_egreso_id,
                    concepto=f"Factura {empresa_emisora.strip()}"
                    + (f" #{numero_factura}" if numero_factura else ""),
                    monto=monto_total,
                    fecha=fecha_factura or date.today(),
                    comprobante_path=ruta_imagen,
                    numero_factura=numero_factura,
                )
                session.add(egreso)
                session.flush()
                egreso_id = egreso.id

            factura = Factura(
                ruta_imagen=ruta_imagen,
                monto_total=monto_total,
                iva=iva,
                exento=exento,
                base_imponible=base_imponible,
                empresa_emisora=empresa_emisora.strip(),
                fecha_factura=fecha_factura,
                numero_factura=numero_factura,
                rfc_emisor=rfc_emisor,
                conceptos_extraidos=conceptos_extraidos,
                confianza_ocr=confianza_ocr,
                usuario_editado=usuario_editado,
                egreso_id=egreso_id,
            )
            return FacturaRepository(session).create(factura)

    def listar_facturas(self, limit: int = 50) -> List[Factura]:
        """List recent invoices."""
        with db_service.session_scope() as session:
            return FacturaRepository(session).get_recent(limit)
