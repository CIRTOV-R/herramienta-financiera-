#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local PDF generation for commission receipts and reports.

Everything is rendered locally with ReportLab. No network calls, no external
services. The visual language mirrors the "Libro de corretaje" palette.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from core.config import app_config
from core.exceptions import FinancialAppException, InvalidDataError


OXBLOOD = colors.HexColor("#8A3324")
INK = colors.HexColor("#241F1A")
INK2 = colors.HexColor("#5F564B")
INK3 = colors.HexColor("#93887A")
PAPER = colors.HexColor("#FBF8F2")
PAPER_ALT = colors.HexColor("#F6F1E6")
RULE = colors.HexColor("#D9D0BF")


class PDFGenerationError(FinancialAppException):
    """Raised when a PDF cannot be written to disk."""


class _NumberedCanvas(canvas.Canvas):
    """Canvas that renders "Página X de Y" after the full document is built."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(page_count)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count: int) -> None:
        width, _ = letter
        self.setStrokeColor(RULE)
        self.setLineWidth(0.5)
        self.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
        self.setFillColor(INK3)
        self.setFont("Helvetica", 8)
        self.drawString(
            18 * mm, 10 * mm, "Generado localmente · sin conexión externa"
        )
        self.drawRightString(
            width - 18 * mm,
            10 * mm,
            f"Página {self._pageNumber} de {page_count}",
        )


class ComisionPDFService:
    """Render commission receipts and history reports to PDF."""

    REQUIRED_RECIBO = (
        "asesor_nombre",
        "fecha",
        "prima_total",
        "monto_comision",
    )

    # ---------------------------------------------------------------- helpers
    def _styles(self) -> dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        return {
            "normal": base["Normal"],
            "title": ParagraphStyle(
                "LedgerTitle",
                parent=base["Title"],
                fontName="Helvetica-Bold",
                fontSize=18,
                leading=21,
                textColor=INK,
                alignment=0,
                spaceAfter=0,
            ),
            "subtitle": ParagraphStyle(
                "LedgerSubtitle",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                textColor=INK2,
            ),
            "section": ParagraphStyle(
                "LedgerSection",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=11,
                textColor=OXBLOOD,
                spaceBefore=6,
                spaceAfter=4,
            ),
            "label": ParagraphStyle(
                "LedgerLabel",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=9,
                leading=12,
                textColor=INK2,
            ),
            "value": ParagraphStyle(
                "LedgerValue",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=9.5,
                leading=12,
                textColor=INK,
            ),
            "money": ParagraphStyle(
                "LedgerMoney",
                parent=base["Normal"],
                fontName="Courier-Bold",
                fontSize=10,
                leading=12,
                textColor=INK,
                alignment=TA_RIGHT,
            ),
            "right": ParagraphStyle(
                "LedgerRight",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                textColor=INK2,
                alignment=TA_RIGHT,
            ),
            "center": ParagraphStyle(
                "LedgerCenter",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                textColor=INK2,
                alignment=TA_CENTER,
            ),
            "table_head": ParagraphStyle(
                "LedgerTableHead",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=7.5,
                leading=9,
                textColor=PAPER,
            ),
            "table_cell": ParagraphStyle(
                "LedgerTableCell",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=7.5,
                leading=9,
                textColor=INK,
            ),
            "table_money": ParagraphStyle(
                "LedgerTableMoney",
                parent=base["Normal"],
                fontName="Courier",
                fontSize=7.5,
                leading=9,
                textColor=INK,
                alignment=TA_RIGHT,
            ),
        }

    def _firma_data(self) -> dict[str, Optional[str]]:
        try:
            from services.empresa_service import EmpresaService

            empresa = EmpresaService().obtener_datos_firma_propia()
            if empresa is not None:
                return {
                    "nombre": empresa.nombre,
                    "rfc": empresa.rfc,
                    "telefono": empresa.telefono,
                    "email": empresa.email,
                    "direccion": empresa.direccion,
                }
        except Exception:
            pass
        return {
            "nombre": app_config.NAME,
            "rfc": None,
            "telefono": None,
            "email": None,
            "direccion": None,
        }

    @staticmethod
    def _text(value: Any) -> str:
        if value is None:
            return "—"
        return escape(str(value))

    @staticmethod
    def _money(value: Any) -> str:
        if value is None or value == "":
            return "—"
        return f"Bs.S {float(value):,.2f}"

    @staticmethod
    def _usd(value: Any) -> str:
        if value is None or value == "":
            return "—"
        return f"USD {float(value):,.2f}"

    @staticmethod
    def _percent(value: Any, decimals: int = 2) -> str:
        if value is None or value == "":
            return "—"
        return f"{float(value):.{decimals}f}%"

    @staticmethod
    def _date(value: Any) -> str:
        if isinstance(value, datetime):
            return value.strftime("%d/%m/%Y %H:%M")
        if isinstance(value, date):
            return value.strftime("%d/%m/%Y")
        if not value:
            return "—"
        return str(value)

    @staticmethod
    def _fecha_archivo(value: Any) -> str:
        if isinstance(value, datetime):
            return value.strftime("%Y%m%d")
        if isinstance(value, date):
            return value.strftime("%Y%m%d")
        return date.today().strftime("%Y%m%d")

    def _validate_recibo(self, venta_data: dict) -> None:
        if not isinstance(venta_data, dict) or not venta_data:
            raise InvalidDataError(
                "Los datos de la comisión son obligatorios para generar el PDF"
            )
        faltantes = [
            key
            for key in self.REQUIRED_RECIBO
            if venta_data.get(key) in (None, "")
        ]
        if faltantes:
            raise InvalidDataError(
                "Faltan datos de la comisión: " + ", ".join(faltantes)
            )

    def _validate_reporte(self, ventas_list: list) -> None:
        if not ventas_list:
            raise InvalidDataError(
                "No hay comisiones para exportar en el período seleccionado"
            )
        for item in ventas_list:
            if not isinstance(item, dict):
                raise InvalidDataError(
                    "Cada comisión del reporte debe ser un diccionario de datos"
                )
            if item.get("asesor_nombre") in (None, ""):
                raise InvalidDataError(
                    "Todas las comisiones del reporte deben tener asesor"
                )

    def _destino(self, filepath: str | Path) -> Path:
        if not filepath:
            raise InvalidDataError("Debe indicar una ruta para guardar el PDF")
        destino = Path(filepath).expanduser().resolve()
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise PDFGenerationError(
                f"No se pudo crear la carpeta de destino: {exc}"
            ) from exc
        return destino

    def _header(
        self, styles: dict[str, ParagraphStyle], titulo: str, subtitulo: str
    ) -> list:
        firma = self._firma_data()
        nombre = self._text(firma.get("nombre"))
        detalles = []
        if firma.get("rfc"):
            detalles.append(f"RIF: {self._text(firma['rfc'])}")
        if firma.get("telefono"):
            detalles.append(f"Tel: {self._text(firma['telefono'])}")
        if firma.get("email"):
            detalles.append(self._text(firma["email"]))
        if firma.get("direccion"):
            detalles.append(self._text(firma["direccion"]))

        left = [
            Paragraph(nombre, styles["title"]),
            Paragraph("Corretaje de seguros", styles["subtitle"]),
            Spacer(1, 3),
            Paragraph(" · ".join(detalles) or "Perfil de la firma", styles["subtitle"]),
        ]
        right = [
            Paragraph(titulo, styles["value"]),
            Paragraph(subtitulo, styles["right"]),
            Paragraph(
                f"Emitido: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                styles["right"],
            ),
        ]

        header = Table([[left, right]], colWidths=[115 * mm, 60 * mm])
        header.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, -1), 1, INK),
                ]
            )
        )
        return [header, Spacer(1, 10)]

    def _kv_table(
        self,
        styles: dict[str, ParagraphStyle],
        rows: list[tuple[str, str]],
    ) -> Table:
        data = [
            [Paragraph(self._text(label), styles["label"]),
             Paragraph(value, styles["value"])]
            for label, value in rows
        ]
        table = Table(data, colWidths=[62 * mm, 113 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LINEBELOW", (0, 0), (-1, -2), 0.25, RULE),
                ]
            )
        )
        return table

    def _base_doc(self, destino: Path, title: str) -> SimpleDocTemplate:
        return SimpleDocTemplate(
            str(destino),
            pagesize=letter,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=20 * mm,
            title=title,
            author=app_config.NAME,
            creator="Herramienta Financiera · ReportLab",
        )

    # ----------------------------------------------------------------- recibo
    def generar_recibo_comision_pdf(
        self, venta_data: dict, filepath: str | Path
    ) -> str:
        """Generate a single commission settlement receipt."""
        self._validate_recibo(venta_data)
        destino = self._destino(filepath)
        styles = self._styles()

        try:
            doc = self._base_doc(destino, "Recibo de comisión")
            story = self._header(
                styles,
                "RECIBO DE COMISIÓN",
                "Liquidación individual",
            )

            story.append(Paragraph("DATOS DE LA OPERACIÓN", styles["section"]))
            story.append(
                self._kv_table(
                    styles,
                    [
                        ("Póliza / referencia", self._text(venta_data.get("numero_poliza"))),
                        ("Fecha de venta", self._text(self._date(venta_data.get("fecha")))),
                        ("Asesor", self._text(venta_data.get("asesor_nombre"))),
                        ("Nivel del asesor", self._text(venta_data.get("nivel"))),
                        ("Producto financiero", self._text(venta_data.get("producto"))),
                        ("Compañía aseguradora", self._text(venta_data.get("compania"))),
                        ("Ramo / tipo", self._text(venta_data.get("ramo_tipo"))),
                        ("Moneda original", self._text(venta_data.get("moneda", "BS"))),
                    ],
                )
            )

            story.append(Spacer(1, 6))
            story.append(Paragraph("LIQUIDACIÓN", styles["section"]))
            filas = [
                ("Prima total (Bs.S)", self._money(venta_data.get("prima_total"))),
                ("Prima total (USD)", self._usd(venta_data.get("prima_total_usd"))),
                (
                    "Tasa del día (Bs.S/USD)",
                    (
                        f"{float(venta_data['tasa_cambio']):,.4f}"
                        if venta_data.get("tasa_cambio")
                        else "—"
                    ),
                ),
                (
                    "Comisión de la compañía",
                    self._percent(venta_data.get("porcentaje_compania")),
                ),
                (
                    "Porcentaje del nivel",
                    self._percent(venta_data.get("porcentaje_nivel")),
                ),
                (
                    "Porcentaje efectivo del asesor",
                    self._percent(venta_data.get("porcentaje_efectivo"), 4),
                ),
            ]
            story.append(self._kv_table(styles, filas))

            story.append(Spacer(1, 6))
            total = Table(
                [
                    [
                        Paragraph("COMISIÓN AL ASESOR", styles["label"]),
                        Paragraph(
                            self._money(venta_data.get("monto_comision")),
                            styles["money"],
                        ),
                    ]
                ],
                colWidths=[100 * mm, 75 * mm],
            )
            total.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), PAPER_ALT),
                        ("BOX", (0, 0), (-1, -1), 0.75, OXBLOOD),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]
                )
            )
            story.append(total)

            diferenciales = venta_data.get("diferenciales") or []
            story.append(Spacer(1, 8))
            story.append(
                Paragraph("DIFERENCIALES EN LA RED", styles["section"])
            )
            if diferenciales:
                data = [
                    [
                        Paragraph("Asesor", styles["table_head"]),
                        Paragraph("Nivel", styles["table_head"]),
                        Paragraph("Diferencial", styles["table_head"]),
                        Paragraph("Monto", styles["table_head"]),
                    ]
                ]
                total_dif = 0.0
                for item in diferenciales:
                    monto = float(item.get("monto") or 0)
                    total_dif += monto
                    data.append(
                        [
                            Paragraph(
                                self._text(item.get("asesor_nombre")),
                                styles["table_cell"],
                            ),
                            Paragraph(
                                self._text(item.get("nivel")),
                                styles["table_cell"],
                            ),
                            Paragraph(
                                self._percent(item.get("porcentaje_diferencial"), 4),
                                styles["table_money"],
                            ),
                            Paragraph(self._money(monto), styles["table_money"]),
                        ]
                    )
                data.append(
                    [
                        Paragraph("Total diferenciales", styles["table_cell"]),
                        Paragraph("", styles["table_cell"]),
                        Paragraph("", styles["table_cell"]),
                        Paragraph(self._money(total_dif), styles["table_money"]),
                    ]
                )
                tabla = Table(
                    data,
                    colWidths=[80 * mm, 35 * mm, 30 * mm, 30 * mm],
                    repeatRows=1,
                )
                tabla.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), INK),
                            ("GRID", (0, 0), (-1, -1), 0.25, RULE),
                            ("BACKGROUND", (0, -1), (-1, -1), PAPER_ALT),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 5),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(tabla)
            else:
                story.append(
                    Paragraph(
                        "Sin superiores con diferencial.",
                        styles["label"],
                    )
                )

            observaciones = venta_data.get("observaciones")
            if observaciones:
                story.append(Spacer(1, 8))
                story.append(Paragraph("OBSERVACIONES", styles["section"]))
                story.append(
                    Paragraph(self._text(observaciones), styles["label"])
                )

            story.append(Spacer(1, 18))
            story.append(
                Table(
                    [
                        [
                            Paragraph(
                                "____________________________",
                                styles["center"],
                            )
                        ],
                        [
                            Paragraph(
                                "Firma / sello de validación",
                                styles["center"],
                            )
                        ],
                    ],
                    colWidths=[175 * mm],
                )
            )

            doc.build(story, canvasmaker=_NumberedCanvas)
            return str(destino)
        except FinancialAppException:
            raise
        except OSError as exc:
            raise PDFGenerationError(
                f"No se pudo guardar el PDF en {destino}: {exc}"
            ) from exc
        except Exception as exc:
            raise PDFGenerationError(
                f"Error al generar el recibo PDF: {exc}"
            ) from exc

    # ---------------------------------------------------------------- reporte
    def generar_reporte_comisiones_pdf(
        self, ventas_list: list, filtro_info: dict, filepath: str | Path
    ) -> str:
        """Generate a consolidated commission history report."""
        self._validate_reporte(ventas_list)
        destino = self._destino(filepath)
        styles = self._styles()

        try:
            doc = self._base_doc(destino, "Reporte de comisiones")
            story = self._header(
                styles,
                "REPORTE DE COMISIONES",
                "Historial liquidado",
            )

            filtros = filtro_info or {}
            periodo = filtros.get("periodo") or "Todo el historial"
            asesor = filtros.get("asesor") or "Todos los asesores"
            story.append(
                self._kv_table(
                    styles,
                    [
                        ("Período", self._text(periodo)),
                        ("Asesor", self._text(asesor)),
                        ("Comisiones incluidas", str(len(ventas_list))),
                    ],
                )
            )

            total_prima = sum(
                float(item.get("prima_total") or 0) for item in ventas_list
            )
            total_comision = sum(
                float(item.get("monto_comision") or 0) for item in ventas_list
            )
            total_diferencial = sum(
                sum(
                    float(d.get("monto") or 0)
                    for d in (item.get("diferenciales") or [])
                )
                for item in ventas_list
            )

            story.append(Spacer(1, 6))
            resumen = Table(
                [
                    [
                        Paragraph("Prima acumulada", styles["label"]),
                        Paragraph("Comisión directa", styles["label"]),
                        Paragraph("Diferenciales", styles["label"]),
                        Paragraph("Total red", styles["label"]),
                    ],
                    [
                        Paragraph(self._money(total_prima), styles["money"]),
                        Paragraph(self._money(total_comision), styles["money"]),
                        Paragraph(self._money(total_diferencial), styles["money"]),
                        Paragraph(
                            self._money(total_comision + total_diferencial),
                            styles["money"],
                        ),
                    ],
                ],
                colWidths=[44 * mm, 44 * mm, 44 * mm, 43 * mm],
            )
            resumen.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), PAPER_ALT),
                        ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                        ("INNERGRID", (0, 0), (-1, -1), 0.25, RULE),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(resumen)

            story.append(Spacer(1, 8))
            story.append(Paragraph("DETALLE DE COMISIONES", styles["section"]))
            data = [
                [
                    Paragraph("Fecha", styles["table_head"]),
                    Paragraph("Póliza", styles["table_head"]),
                    Paragraph("Asesor", styles["table_head"]),
                    Paragraph("Nivel", styles["table_head"]),
                    Paragraph("Compañía", styles["table_head"]),
                    Paragraph("Prima Bs.S", styles["table_head"]),
                    Paragraph("% efectivo", styles["table_head"]),
                    Paragraph("Comisión", styles["table_head"]),
                ]
            ]
            for item in ventas_list:
                data.append(
                    [
                        Paragraph(
                            self._text(self._date(item.get("fecha"))),
                            styles["table_cell"],
                        ),
                        Paragraph(
                            self._text(item.get("numero_poliza")),
                            styles["table_cell"],
                        ),
                        Paragraph(
                            self._text(item.get("asesor_nombre")),
                            styles["table_cell"],
                        ),
                        Paragraph(
                            self._text(item.get("nivel")),
                            styles["table_cell"],
                        ),
                        Paragraph(
                            self._text(item.get("compania")),
                            styles["table_cell"],
                        ),
                        Paragraph(
                            self._money(item.get("prima_total")),
                            styles["table_money"],
                        ),
                        Paragraph(
                            self._percent(item.get("porcentaje_efectivo"), 4),
                            styles["table_money"],
                        ),
                        Paragraph(
                            self._money(item.get("monto_comision")),
                            styles["table_money"],
                        ),
                    ]
                )

            tabla = Table(
                data,
                colWidths=[20 * mm, 24 * mm, 38 * mm, 20 * mm, 32 * mm, 24 * mm, 20 * mm, 24 * mm],
                repeatRows=1,
            )
            tabla.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), INK),
                        ("GRID", (0, 0), (-1, -1), 0.25, RULE),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PAPER, PAPER_ALT]),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(tabla)

            doc.build(story, canvasmaker=_NumberedCanvas)
            return str(destino)
        except FinancialAppException:
            raise
        except OSError as exc:
            raise PDFGenerationError(
                f"No se pudo guardar el PDF en {destino}: {exc}"
            ) from exc
        except Exception as exc:
            raise PDFGenerationError(
                f"Error al generar el reporte PDF: {exc}"
            ) from exc
