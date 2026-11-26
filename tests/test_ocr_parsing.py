#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date

import pytest

from services.ocr.ocr_service import OCRService


@pytest.fixture
def service():
    return OCRService()


class TestParseInvoiceData:
    def test_total_extraction(self, service):
        text = "EMPRESA ABC SA\nFACTURA\nSUBTOTAL: 1000.00\nIVA: 160.00\nTOTAL: $1160.00"
        data = service.parse_invoice_data(text)
        assert data["monto_total"] == 1160.00
        assert data["iva"] == 160.00
        assert data["base_imponible"] == 1000.00

    def test_exento_extraction(self, service):
        text = "TOTAL: 1160.00\nIVA: 160.00\nEXENTO: 200.00"
        data = service.parse_invoice_data(text)
        assert data["exento"] == 200.00
        assert data["base_imponible"] == 800.00

    def test_rfc_extraction(self, service):
        text = "RFC: EAB950715QX4\nTOTAL: 500.00"
        data = service.parse_invoice_data(text)
        assert data["rfc_emisor"] == "EAB950715QX4"

    def test_folio_extraction(self, service):
        text = "FOLIO: A-12345\nTOTAL: 100.00"
        data = service.parse_invoice_data(text)
        assert data["numero_factura"] == "A-12345"

    def test_date_ddmmyyyy(self, service):
        text = "FECHA: 15/03/2025\nTOTAL: 100.00"
        data = service.parse_invoice_data(text)
        assert data["fecha_factura"] == date(2025, 3, 15)

    def test_european_amount_format(self, service):
        text = "TOTAL: $1.160,00"
        data = service.parse_invoice_data(text)
        assert data["monto_total"] == 1160.00

    def test_no_data_returns_none(self, service):
        data = service.parse_invoice_data("texto sin datos financieros")
        assert data["monto_total"] is None
        assert data["iva"] is None
        assert data["base_imponible"] is None

    def test_conceptos_preserved(self, service):
        text = "TOTAL: 100.00"
        data = service.parse_invoice_data(text)
        assert data["conceptos_extraidos"] == text
