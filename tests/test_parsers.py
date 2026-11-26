#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pytest
from datetime import date

from utils.parsers import (
    parse_monto,
    parse_fecha,
    parse_porcentaje,
    calcular_comision,
    format_monto,
)
from core.exceptions import InvalidDataError


class TestParseMonto:
    def test_simple(self):
        assert parse_monto("1000.50") == 1000.50

    def test_with_dollar(self):
        assert parse_monto("$1,000.50") == 1000.50

    def test_with_bolivares(self):
        assert parse_monto("Bs.S 1.000,50") == 1000.50
        assert parse_monto("Bs.S 1,000.50") == 1000.50

    def test_with_usd(self):
        assert parse_monto("USD 1,000.50") == 1000.50

    def test_european_format(self):
        assert parse_monto("1.000,50") == 1000.50

    def test_comma_decimal(self):
        assert parse_monto("100,50") == 100.50

    def test_empty_raises(self):
        with pytest.raises(InvalidDataError):
            parse_monto("")

    def test_invalid_raises(self):
        with pytest.raises(InvalidDataError):
            parse_monto("abc")


class TestParseFecha:
    def test_ddmmyyyy(self):
        assert parse_fecha("15/03/2025") == date(2025, 3, 15)

    def test_yyyy_mm_dd(self):
        assert parse_fecha("2025-03-15") == date(2025, 3, 15)

    def test_empty_raises(self):
        with pytest.raises(InvalidDataError):
            parse_fecha("")

    def test_invalid_raises(self):
        with pytest.raises(InvalidDataError):
            parse_fecha("15/13/2025")


class TestParsePorcentaje:
    def test_valid_values(self):
        assert parse_porcentaje("5") == 5.0
        assert parse_porcentaje("10") == 10.0
        assert parse_porcentaje("15") == 15.0
        assert parse_porcentaje("20") == 20.0

    def test_percent_sign(self):
        assert parse_porcentaje("10%") == 10.0

    def test_invalid_value_raises(self):
        with pytest.raises(InvalidDataError):
            parse_porcentaje("7")


class TestCalcularComision:
    def test_5_percent(self):
        assert calcular_comision(10000, 5.0) == 500.00

    def test_10_percent(self):
        assert calcular_comision(10000, 10.0) == 1000.00

    def test_15_percent(self):
        assert calcular_comision(10000, 15.0) == 1500.00

    def test_20_percent(self):
        assert calcular_comision(10000, 20.0) == 2000.00

    def test_rounding(self):
        assert calcular_comision(999.99, 10.0) == 100.00

    def test_negative_monto_raises(self):
        with pytest.raises(InvalidDataError):
            calcular_comision(-100, 10.0)

    def test_invalid_porcentaje_raises(self):
        with pytest.raises(InvalidDataError):
            calcular_comision(100, 7.0)


class TestFormatMonto:
    def test_format(self):
        assert format_monto(1500.5) == "Bs.S 1,500.50"

    def test_none(self):
        assert format_monto(None) == "Bs.S 0.00"
