#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reports: income, expenses, advisor metrics and the general picture."""

from __future__ import annotations

import math
from typing import Optional

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    InvalidDataError,
)
from services.reporte_service import PERIODOS, ReporteService, rango_periodo
from ui.components.charts import BarChart, DonutChart, fmt_compact
from ui.components.ui import Col, Panel, button, label, panel_title, table
from ui.styles.tokens import Color, Radius, Space
from ui.views.responsive import ResponsiveView
from utils.parsers import format_monto, parse_monto


def format_usd(value: Optional[float]) -> str:
    if value is None:
        return "—"
    return f"$ {value:,.2f}"


class ReporteView(ResponsiveView):
    """Read-only dashboard for money in, money out and sales performance."""

    SECTIONS = [
        ("general", "General"),
        ("ingresos", "Ingresos"),
        ("egresos", "Egresos"),
        ("asesores", "Asesores de Ventas"),
    ]

    PERIODOS = [
        ("semanal", "Semanal"),
        ("mensual", "Mensual"),
        ("anual", "Anual"),
    ]

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.service = ReporteService()
        self._periodo = "mensual"
        self._seccion = "general"
        self._tasa: Optional[float] = None
        self._vendedores = []
        self._vendedor_map: dict[str, object] = {}
        self._vendedor_values: list[str] = []
        self._selected_agent = None
        self._grid_groups: list[tuple] = []
        self._section_buttons: dict[str, ctk.CTkButton] = {}
        self._period_buttons: dict[str, ctk.CTkButton] = {}
        self._section_frames: dict[str, ctk.CTkScrollableFrame] = {}

        self._build_toolbar()
        self._build_sections()
        self._show_section("general", refresh=False)
        self.refresh()
        self.apply_layout(False)

    # --------------------------------------------------------------- toolbar
    def _build_toolbar(self) -> None:
        self.toolbar = Panel(self, pad=Space.md)
        self.toolbar.grid(row=0, column=0, sticky="ew", pady=(0, Space.md))
        body = self.toolbar.body
        body.grid_columnconfigure(0, weight=1)

        view_row = ctk.CTkFrame(body, fg_color="transparent")
        view_row.grid(row=0, column=0, sticky="ew")
        label(
            view_row, "VISTA", size=9, weight="bold", color=Color.ink3
        ).pack(side="left", padx=(0, Space.sm))
        for key, text in self.SECTIONS:
            item = button(
                view_row,
                text,
                variant="ghost",
                width=118 if key == "asesores" else 90,
                height=30,
                command=lambda value=key: self._show_section(value),
            )
            item.pack(side="left", padx=(0, Space.xs))
            self._section_buttons[key] = item

        period_row = ctk.CTkFrame(body, fg_color="transparent")
        period_row.grid(row=1, column=0, sticky="ew", pady=(Space.sm, 0))

        label(
            period_row, "PERÍODO", size=9, weight="bold", color=Color.ink3
        ).grid(row=0, column=0, padx=(0, Space.sm))
        for index, (key, text) in enumerate(self.PERIODOS, start=1):
            item = button(
                period_row,
                text,
                variant="ghost",
                width=88,
                height=30,
                command=lambda value=key: self._set_periodo(value),
            )
            item.grid(row=0, column=index, padx=(0, Space.xs))
            self._period_buttons[key] = item

        label(
            period_row, "TASA Bs.S / USD", size=9, weight="bold", color=Color.ink3
        ).grid(row=0, column=5, padx=(Space.lg, Space.xs))
        self.rate_entry = ctk.CTkEntry(
            period_row,
            width=92,
            height=30,
            corner_radius=Radius.control,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=ctk.CTkFont(size=12),
            placeholder_text="Opcional",
        )
        self.rate_entry.grid(row=0, column=6)
        button(
            period_row,
            "Aplicar",
            variant="quiet",
            width=70,
            height=30,
            command=self._aplicar_tasa,
        ).grid(row=0, column=7, padx=(Space.xs, Space.md))

        self.range_label = label(
            body, "", size=10, color=Color.ink3, anchor="e"
        )
        self.range_label.grid(row=2, column=0, sticky="e", pady=(Space.xs, 0))
        self._style_toggles()

    def _style_toggles(self) -> None:
        for key, item in self._section_buttons.items():
            self._style_toggle(item, key == self._seccion)
        for key, item in self._period_buttons.items():
            self._style_toggle(item, key == self._periodo)

    @staticmethod
    def _style_toggle(item: ctk.CTkButton, active: bool) -> None:
        if active:
            item.configure(
                fg_color=Color.accent,
                hover_color=Color.accent_hover,
                text_color="#FBF8F2",
                border_width=0,
            )
        else:
            item.configure(
                fg_color="transparent",
                hover_color=Color.accent_tint,
                text_color=Color.ink2,
                border_width=1,
                border_color=Color.rule,
            )

    # --------------------------------------------------------------- sections
    def _build_sections(self) -> None:
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        builders = {
            "general": self._build_general,
            "ingresos": self._build_ingresos,
            "egresos": self._build_egresos,
            "asesores": self._build_asesores,
        }
        for key, _text in self.SECTIONS:
            frame = ctk.CTkScrollableFrame(
                self.content,
                fg_color="transparent",
                corner_radius=0,
                scrollbar_button_color=Color.rule,
                scrollbar_button_hover_color=Color.ink3,
            )
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_columnconfigure(0, weight=1)
            self._section_frames[key] = frame
            builders[key](frame)

    # ------------------------------------------------------------------ cards
    def _metric_card(
        self,
        parent,
        caption: str,
        value: str = "—",
        detail: str = "",
        *,
        tone: str = Color.ink,
        tint: str = Color.panel,
    ):
        card = ctk.CTkFrame(
            parent,
            fg_color=tint,
            corner_radius=Radius.panel,
            border_width=1,
            border_color=Color.rule,
        )
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=Space.lg, pady=Space.md)
        label(
            inner,
            caption.upper(),
            size=9,
            weight="bold",
            color=Color.ink3,
            anchor="w",
        ).pack(fill="x", anchor="w")
        value_label = label(
            inner, value, size=20, weight="bold", mono=True, color=tone
        )
        value_label.pack(fill="x", anchor="w", pady=(3, 0))
        detail_label = label(
            inner,
            detail,
            size=10,
            color=Color.ink3,
            anchor="w",
            justify="left",
            wraplength=240,
        )
        detail_label.pack(fill="x", anchor="w", pady=(1, 0))
        return card, value_label, detail_label

    def _build_kpis(self, parent, row: int, specs: list[dict]):
        host = ctk.CTkFrame(parent, fg_color="transparent")
        host.grid(row=row, column=0, sticky="ew", pady=(0, Space.md))
        cards = []
        value_labels = {}
        for spec in specs:
            card, value_label, detail_label = self._metric_card(
                host,
                spec["caption"],
                spec.get("value", "—"),
                spec.get("detail", ""),
                tone=spec.get("tone", Color.ink),
                tint=spec.get("tint", Color.panel),
            )
            cards.append(card)
            value_labels[spec["key"]] = (value_label, detail_label)
        self._collect_grid(host, cards, len(cards), min(2, len(cards)))
        return value_labels

    def _build_highlights(self, parent, row: int):
        host = ctk.CTkFrame(parent, fg_color="transparent")
        host.grid(row=row, column=0, sticky="ew", pady=(0, Space.md))
        top_card, top_value, top_detail = self._metric_card(
            host,
            "Producto más vendido",
            "—",
            "Sin ventas registradas",
            tint=Color.success_tint,
        )
        bottom_card, bottom_value, bottom_detail = self._metric_card(
            host,
            "Producto menos vendido",
            "—",
            "Sin ventas registradas",
            tint=Color.danger_tint,
        )
        self._collect_grid(host, [top_card, bottom_card], 2, 1)
        return (top_value, top_detail), (bottom_value, bottom_detail)

    def _collect_grid(
        self, host, items, wide_columns: int, compact_columns: int
    ) -> None:
        self._grid_groups.append((host, items, wide_columns, compact_columns))
        self._grid_items(host, items, wide_columns)

    @staticmethod
    def _grid_items(host, items, columns: int) -> None:
        columns = max(1, columns)
        for item in items:
            item.grid_forget()
        for index in range(8):
            host.grid_columnconfigure(index, weight=0, uniform="")
        for index in range(columns):
            host.grid_columnconfigure(index, weight=1, uniform="report")
        rows = max(1, math.ceil(len(items) / columns))
        for index in range(rows):
            host.grid_rowconfigure(index, weight=0)
        for index, item in enumerate(items):
            row, column = divmod(index, columns)
            item.grid(
                row=row,
                column=column,
                sticky="nsew",
                padx=(Space.md if column else 0, 0),
                pady=(Space.md if row else 0, 0),
            )

    def _build_table_panel(
        self,
        parent,
        row: int,
        title: str,
        caption: str,
        columns: list[Col],
        *,
        height: int = 10,
    ):
        panel = Panel(parent)
        body = panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        panel_title(body, title, caption).grid(
            row=0, column=0, sticky="ew", pady=(0, Space.sm)
        )
        wrap, tree = table(body, columns, height=height)
        wrap.grid(row=1, column=0, sticky="nsew")
        panel.grid(row=row, column=0, sticky="ew")
        return panel, tree

    # --------------------------------------------------------------- general
    def _build_general(self, tab) -> None:
        self.general_kpis = self._build_kpis(
            tab,
            0,
            [
                {
                    "key": "utilidad",
                    "caption": "Utilidad del período",
                    "detail": "Ingresos menos egresos",
                },
                {
                    "key": "ingresos",
                    "caption": "Ingresos",
                    "detail": "Todo lo que entró",
                },
                {
                    "key": "egresos",
                    "caption": "Egresos",
                    "detail": "Todo lo que salió",
                },
                {
                    "key": "ventas",
                    "caption": "Prima vendida",
                    "detail": "Ventas del período",
                },
            ],
        )

        charts = ctk.CTkFrame(tab, fg_color="transparent")
        charts.grid(row=1, column=0, sticky="ew", pady=(0, Space.md))
        self.general_cash_chart = BarChart(
            charts,
            "Ingresos y egresos",
            "Comparativo del período seleccionado",
        )
        self.general_product_chart = DonutChart(
            charts,
            "Productos vendidos",
            "Participación sobre la prima en Bs.S",
        )
        self._collect_grid(
            charts, [self.general_cash_chart, self.general_product_chart], 2, 1
        )

        self.general_top, self.general_bottom = self._build_highlights(tab, 2)

        self.general_products_panel, self.general_products_tree = (
            self._build_table_panel(
                tab,
                3,
                "Detalle de productos",
                "Unidades, prima y comisión por producto vendido.",
                [
                    Col("producto", "Producto", 190, stretch=True),
                    Col("compania", "Compañía", 150),
                    Col("unidades", "Ventas", 64, "e"),
                    Col("prima_bs", "Prima Bs.S", 120, "e"),
                    Col("prima_usd", "Prima USD", 110, "e"),
                    Col("comision", "Comisión Bs.S", 120, "e"),
                ],
                height=8,
            )
        )
        self.general_products_tree.tag_configure(
            "top", background=Color.success_tint
        )
        self.general_products_tree.tag_configure(
            "bottom", background=Color.danger_tint
        )

    # --------------------------------------------------------------- incomes
    def _build_ingresos(self, tab) -> None:
        self.income_kpis = self._build_kpis(
            tab,
            0,
            [
                {"key": "total_bs", "caption": "Ingresos en Bs.S"},
                {"key": "total_usd", "caption": "Equivalente en USD"},
                {"key": "count", "caption": "Movimientos"},
            ],
        )

        chart_host = ctk.CTkFrame(tab, fg_color="transparent")
        chart_host.grid(row=1, column=0, sticky="ew", pady=(0, Space.md))
        self.income_chart = BarChart(
            chart_host,
            "Ingresos por período",
            "Fecha, tipo y origen de cada movimiento",
        )
        self._collect_grid(chart_host, [self.income_chart], 1, 1)

        self.income_panel, self.income_tree = self._build_table_panel(
            tab,
            2,
            "Todos los ingresos",
            "Quién vendió, qué se vendió, de dónde proviene y cuándo.",
            [
                Col("fecha", "Fecha", 92, "center"),
                Col("hora", "Hora", 54, "center"),
                Col("tipo", "Tipo", 118),
                Col("concepto", "Concepto", 220, stretch=True),
                Col("vendido_por", "Vendido por", 130),
                Col("producto", "Producto", 180),
                Col("origen", "Origen", 150),
                Col("referencia", "Referencia", 100),
                Col("monto_bs", "Bs.S", 112, "e"),
                Col("monto_usd", "USD", 100, "e"),
            ],
            height=11,
        )

    # --------------------------------------------------------------- expenses
    def _build_egresos(self, tab) -> None:
        self.expense_kpis = self._build_kpis(
            tab,
            0,
            [
                {"key": "total_bs", "caption": "Egresos en Bs.S"},
                {"key": "total_usd", "caption": "Equivalente en USD"},
                {"key": "count", "caption": "Movimientos"},
            ],
        )

        chart_host = ctk.CTkFrame(tab, fg_color="transparent")
        chart_host.grid(row=1, column=0, sticky="ew", pady=(0, Space.md))
        self.expense_chart = BarChart(
            chart_host,
            "Egresos por período",
            "Salidas de caja clasificadas por fecha",
        )
        self._collect_grid(chart_host, [self.expense_chart], 1, 1)

        self.expense_panel, self.expense_tree = self._build_table_panel(
            tab,
            2,
            "Todos los egresos",
            "Concepto, categoría, proveedor, fecha y montos.",
            [
                Col("fecha", "Fecha", 92, "center"),
                Col("hora", "Hora", 54, "center"),
                Col("concepto", "Concepto", 230, stretch=True),
                Col("categoria", "Categoría", 120),
                Col("proveedor", "Proveedor", 150),
                Col("metodo", "Método", 100),
                Col("referencia", "Factura", 100),
                Col("monto_bs", "Bs.S", 112, "e"),
                Col("monto_usd", "USD", 100, "e"),
            ],
            height=11,
        )

    # --------------------------------------------------------------- advisors
    def _build_asesores(self, tab) -> None:
        self.agent_filter_panel = Panel(tab, pad=Space.md)
        self.agent_filter_panel.grid(
            row=0, column=0, sticky="ew", pady=(0, Space.md)
        )
        body = self.agent_filter_panel.body
        body.grid_columnconfigure(3, weight=1)

        label(
            body, "ASESOR DE VENTAS", size=9, weight="bold", color=Color.ink3
        ).grid(row=0, column=0, sticky="w", padx=(0, Space.sm))
        self.agent_search = ctk.CTkEntry(
            body,
            placeholder_text="Buscar por nombre…",
            width=170,
            height=32,
            corner_radius=Radius.control,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=ctk.CTkFont(size=12),
        )
        self.agent_search.grid(row=0, column=1, sticky="w")
        self.agent_search.bind("<KeyRelease>", self._filter_agents)

        self.agent_var = ctk.StringVar(value="")
        self.agent_combo = ctk.CTkComboBox(
            body,
            values=[],
            variable=self.agent_var,
            width=290,
            height=32,
            corner_radius=Radius.control,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            button_color=Color.panel_alt,
            button_hover_color=Color.accent_tint,
            dropdown_fg_color=Color.panel,
            dropdown_hover_color=Color.accent_tint,
            dropdown_text_color=Color.ink,
            text_color=Color.ink,
            font=ctk.CTkFont(size=12),
            dropdown_font=ctk.CTkFont(size=12),
            state="readonly",
            command=self._on_agent_selected,
        )
        self.agent_combo.grid(row=0, column=2, sticky="w", padx=(Space.sm, 0))

        self.agent_hint = label(
            body,
            "Seleccione un asesor para ver su métrica completa.",
            size=10,
            color=Color.ink3,
            anchor="w",
        )
        self.agent_hint.grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(Space.xs, 0)
        )

        self.agent_kpis = self._build_kpis(
            tab,
            1,
            [
                {"key": "total_bs", "caption": "Vendido en Bs.S"},
                {"key": "total_usd", "caption": "Vendido en USD"},
                {"key": "comision", "caption": "Comisiones Bs.S"},
                {"key": "ventas", "caption": "Ventas realizadas"},
            ],
        )

        self.agent_top, self.agent_best_month = self._build_highlights(tab, 2)

        charts = ctk.CTkFrame(tab, fg_color="transparent")
        charts.grid(row=3, column=0, sticky="ew", pady=(0, Space.md))
        self.agent_product_chart = DonutChart(
            charts,
            "Productos del asesor",
            "Mezcla histórica de ventas",
        )
        self.agent_period_chart = BarChart(
            charts,
            "Ventas por período",
            "Prima vendida en el período seleccionado",
        )
        self._collect_grid(
            charts, [self.agent_product_chart, self.agent_period_chart], 2, 1
        )

        self.agent_sales_panel, self.agent_sales_tree = self._build_table_panel(
            tab,
            4,
            "Todas las ventas del asesor",
            "Historial completo, de la más reciente a la más antigua.",
            [
                Col("fecha", "Fecha", 92, "center"),
                Col("hora", "Hora", 54, "center"),
                Col("producto", "Producto", 190, stretch=True),
                Col("compania", "Compañía", 150),
                Col("poliza", "Póliza", 110),
                Col("prima_bs", "Prima Bs.S", 120, "e"),
                Col("prima_usd", "Prima USD", 110, "e"),
                Col("comision", "Comisión Bs.S", 120, "e"),
            ],
            height=10,
        )

    # ------------------------------------------------------------- navigation
    def _show_section(self, key: str, refresh: bool = True) -> None:
        if key not in self._section_frames:
            return
        self._seccion = key
        self._style_toggles()
        self._section_frames[key].tkraise()
        if refresh:
            self._refresh_section(key)

    def _set_periodo(self, key: str) -> None:
        self._periodo = key
        self._style_toggles()
        self._refresh_section(self._seccion)

    def _aplicar_tasa(self) -> None:
        self._tasa = self._leer_tasa()
        self._refresh_section(self._seccion)

    # ------------------------------------------------------------------- data
    def _leer_tasa(self) -> Optional[float]:
        text = self.rate_entry.get().strip()
        if not text:
            return None
        try:
            value = parse_monto(text)
        except InvalidDataError:
            return None
        return value if value > 0 else None

    def _load_rate(self) -> None:
        if not self.rate_entry.get().strip():
            try:
                reference = self.service.obtener_tasa_referencia()
            except (DatabaseConnectionError, DatabaseOperationError):
                reference = None
            if reference:
                self.rate_entry.insert(0, f"{reference:.2f}")
        self._tasa = self._leer_tasa()

    def _load_agents(self) -> None:
        try:
            self._vendedores = self.service.listar_vendedores()
        except (DatabaseConnectionError, DatabaseOperationError):
            self._vendedores = []
        self._vendedor_map = {}
        self._vendedor_values = []
        for vendedor in self._vendedores:
            text = (
                f"{vendedor.nombre_completo} · {vendedor.nivel} "
                f"(#{vendedor.id})"
            )
            self._vendedor_values.append(text)
            self._vendedor_map[text] = vendedor

        self._filter_agent_values()

    def _filter_agents(self, _event=None) -> None:
        self._filter_agent_values()
        if self._seccion == "asesores":
            self._refresh_asesores(self._tasa)

    def _filter_agent_values(self) -> None:
        query = self.agent_search.get().strip().lower()
        values = [
            value
            for value in self._vendedor_values
            if query in value.lower()
        ]
        self.agent_combo.configure(
            values=values if values else ["Sin coincidencias"]
        )
        if values:
            current = self.agent_var.get()
            if current not in values:
                self.agent_var.set(values[0])
            self._selected_agent = self._vendedor_map.get(
                self.agent_var.get()
            )
        else:
            self.agent_var.set("Sin coincidencias")
            self._selected_agent = None

    def _on_agent_selected(self, choice: str) -> None:
        self._selected_agent = self._vendedor_map.get(choice)
        self._refresh_asesores(self._tasa)

    def refresh(self) -> None:
        """Reload references and the visible report."""
        try:
            self._load_rate()
            self._load_agents()
            self._refresh_section(self._seccion)
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    def _refresh_section(self, key: str) -> None:
        inicio, fin = rango_periodo(self._periodo)
        self.range_label.configure(
            text=(
                f"{PERIODOS.get(self._periodo, self._periodo)} · "
                f"{inicio:%d/%m/%Y} – {fin:%d/%m/%Y}"
            )
        )
        if key == "general":
            self._refresh_general(self._tasa)
        elif key == "ingresos":
            self._refresh_ingresos(self._tasa)
        elif key == "egresos":
            self._refresh_egresos(self._tasa)
        elif key == "asesores":
            self._refresh_asesores(self._tasa)

    @staticmethod
    def _set_kpi(kpis, key, value, detail=None, tone=None) -> None:
        value_label, detail_label = kpis[key]
        value_label.configure(text=value)
        if tone:
            value_label.configure(text_color=tone)
        if detail is not None:
            detail_label.configure(text=detail)

    # -------------------------------------------------------------- refreshers
    def _refresh_general(self, tasa: Optional[float]) -> None:
        try:
            data = self.service.resumen_general(self._periodo, tasa)
        except (DatabaseConnectionError, DatabaseOperationError):
            return

        utilidad = data["utilidad_bs"]
        positivo = utilidad >= 0
        self._set_kpi(
            self.general_kpis,
            "utilidad",
            format_monto(utilidad),
            ("Ganancia" if positivo else "Pérdida")
            + (
                f" · USD {data['utilidad_usd']:,.2f}"
                if data["utilidad_usd"] is not None
                else ""
            ),
            Color.success if positivo else Color.danger,
        )
        self._set_kpi(
            self.general_kpis,
            "ingresos",
            format_monto(data["total_ingresos_bs"]),
            (
                f"USD {data['total_ingresos_usd']:,.2f}"
                if data["total_ingresos_usd"] is not None
                else "Sin tasa de cambio"
            ),
        )
        self._set_kpi(
            self.general_kpis,
            "egresos",
            format_monto(data["total_egresos_bs"]),
            (
                f"USD {data['total_egresos_usd']:,.2f}"
                if data["total_egresos_usd"] is not None
                else "Sin tasa de cambio"
            ),
        )
        self._set_kpi(
            self.general_kpis,
            "ventas",
            format_monto(data["total_ventas_bs"]),
            (
                f"USD {data['total_ventas_usd']:,.2f} · "
                f"{len(data['productos'])} productos"
                if data["total_ventas_usd"] is not None
                else f"{len(data['productos'])} productos"
            ),
        )

        self.general_cash_chart.set_data(
            data["labels"],
            [
                {
                    "name": "Ingresos",
                    "color": Color.success,
                    "values": data["ingresos_series"],
                },
                {
                    "name": "Egresos",
                    "color": Color.danger,
                    "values": data["egresos_series"],
                },
            ],
        )

        self.general_product_chart.set_data(
            [
                {
                    "label": item["producto"],
                    "value": item["prima_bs"],
                }
                for item in data["productos"]
            ],
            center_label="Prima Bs.S",
        )

        top = data["top_producto"]
        bottom = data["bottom_producto"]
        top_value, top_detail = self.general_top
        bottom_value, bottom_detail = self.general_bottom
        if top:
            top_value.configure(text=top["producto"])
            top_detail.configure(
                text=(
                    f"{top['unidades']} ventas · "
                    f"{format_monto(top['prima_bs'])}"
                )
            )
        else:
            top_value.configure(text="—")
            top_detail.configure(text="Sin ventas registradas")
        if bottom:
            bottom_value.configure(text=bottom["producto"])
            bottom_detail.configure(
                text=(
                    f"{bottom['unidades']} ventas · "
                    f"{format_monto(bottom['prima_bs'])}"
                )
            )
        else:
            bottom_value.configure(text="—")
            bottom_detail.configure(text="Se necesitan al menos dos productos")

        tree = self.general_products_tree
        tree.delete(*tree.get_children())
        top_key = top["key"] if top else None
        bottom_key = bottom["key"] if bottom else None
        for item in data["productos"]:
            tags = ()
            if item["key"] == top_key:
                tags = ("top",)
            elif item["key"] == bottom_key:
                tags = ("bottom",)
            tree.insert(
                "",
                "end",
                values=(
                    item["producto"],
                    item["compania"],
                    item["unidades"],
                    format_monto(item["prima_bs"]),
                    format_usd(item["prima_usd"]),
                    format_monto(item["comision_bs"]),
                ),
                tags=tags,
            )

    def _refresh_ingresos(self, tasa: Optional[float]) -> None:
        try:
            data = self.service.listar_ingresos(self._periodo, tasa)
        except (DatabaseConnectionError, DatabaseOperationError):
            return

        self._set_kpi(
            self.income_kpis,
            "total_bs",
            format_monto(data["total_bs"]),
            "Todo lo que entró en el período",
        )
        self._set_kpi(
            self.income_kpis,
            "total_usd",
            format_usd(data["total_usd"]),
            (
                "Convertido con la tasa aplicada"
                if data["total_usd"] is not None
                else "Indique la tasa Bs.S / USD"
            ),
        )
        self._set_kpi(
            self.income_kpis,
            "count",
            str(data["count"]),
            "Movimientos registrados",
        )
        self.income_chart.set_data(
            data["labels"],
            [
                {
                    "name": "Ingresos",
                    "color": Color.success,
                    "values": data["values"],
                }
            ],
        )

        tree = self.income_tree
        tree.delete(*tree.get_children())
        for row in data["rows"]:
            tree.insert(
                "",
                "end",
                values=(
                    row["fecha_str"],
                    row["hora"],
                    row["tipo"],
                    row["concepto"],
                    row["vendido_por"],
                    row["producto"],
                    row["origen"],
                    row["referencia"],
                    format_monto(row["monto_bs"]),
                    format_usd(row["monto_usd"]),
                ),
            )

    def _refresh_egresos(self, tasa: Optional[float]) -> None:
        try:
            data = self.service.listar_egresos(self._periodo, tasa)
        except (DatabaseConnectionError, DatabaseOperationError):
            return

        self._set_kpi(
            self.expense_kpis,
            "total_bs",
            format_monto(data["total_bs"]),
            "Todo lo que salió en el período",
        )
        self._set_kpi(
            self.expense_kpis,
            "total_usd",
            format_usd(data["total_usd"]),
            (
                "Convertido con la tasa aplicada"
                if data["total_usd"] is not None
                else "Indique la tasa Bs.S / USD"
            ),
        )
        self._set_kpi(
            self.expense_kpis,
            "count",
            str(data["count"]),
            "Movimientos registrados",
        )
        self.expense_chart.set_data(
            data["labels"],
            [
                {
                    "name": "Egresos",
                    "color": Color.danger,
                    "values": data["values"],
                }
            ],
        )

        tree = self.expense_tree
        tree.delete(*tree.get_children())
        for row in data["rows"]:
            tree.insert(
                "",
                "end",
                values=(
                    row["fecha_str"],
                    row["hora"],
                    row["concepto"],
                    row["categoria"],
                    row["proveedor"],
                    row["metodo"],
                    row["referencia"],
                    format_monto(row["monto_bs"]),
                    format_usd(row["monto_usd"]),
                ),
            )

    def _refresh_asesores(self, tasa: Optional[float]) -> None:
        agent = self._selected_agent
        if agent is None:
            self.agent_hint.configure(
                text="No hay asesores que coincidan con la búsqueda."
            )
            self._clear_agent_view()
            return

        self.agent_hint.configure(text=f"#{agent.id} · {agent.nivel}")
        try:
            data = self.service.metricas_asesor(
                agent.id, self._periodo, tasa
            )
        except (DatabaseConnectionError, DatabaseOperationError):
            return
        if not data:
            self._clear_agent_view()
            return

        self._set_kpi(
            self.agent_kpis,
            "total_bs",
            format_monto(data["total_bs"]),
            f"{data['cantidad_ventas']} ventas históricas",
        )
        self._set_kpi(
            self.agent_kpis,
            "total_usd",
            format_usd(data["total_usd"]),
            (
                "Histórico convertido"
                if data["total_usd"] is not None
                else "Indique la tasa Bs.S / USD"
            ),
        )
        self._set_kpi(
            self.agent_kpis,
            "comision",
            format_monto(data["total_comision_bs"]),
            "Comisión directa acumulada",
        )
        self._set_kpi(
            self.agent_kpis,
            "ventas",
            str(data["cantidad_ventas"]),
            "Operaciones registradas",
        )

        top = data["top_producto"]
        best_month = data["mejor_mes"]
        top_value, top_detail = self.agent_top
        month_value, month_detail = self.agent_best_month
        if top:
            top_value.configure(text=top["producto"])
            top_detail.configure(
                text=(
                    f"{top['unidades']} ventas · "
                    f"{format_monto(top['prima_bs'])}"
                )
            )
        else:
            top_value.configure(text="—")
            top_detail.configure(text="Sin ventas registradas")
        if best_month:
            month_value.configure(text=best_month["label"])
            month_detail.configure(
                text=(
                    f"{best_month['unidades']} ventas · "
                    f"{format_monto(best_month['prima_bs'])}"
                )
            )
        else:
            month_value.configure(text="—")
            month_detail.configure(text="Sin ventas registradas")

        self.agent_product_chart.set_data(
            [
                {
                    "label": item["producto"],
                    "value": item["prima_bs"],
                }
                for item in data["productos"]
            ],
            center_label="Prima Bs.S",
        )
        self.agent_period_chart.set_data(
            data["labels"],
            [
                {
                    "name": "Ventas",
                    "color": Color.accent,
                    "values": data["values"],
                }
            ],
            formatter=fmt_compact,
        )

        tree = self.agent_sales_tree
        tree.delete(*tree.get_children())
        for row in data["ventas"]:
            tree.insert(
                "",
                "end",
                values=(
                    row["fecha_str"],
                    row["hora"],
                    row["producto"],
                    row["compania"],
                    row["poliza"],
                    format_monto(row["prima_bs"]),
                    format_usd(row["prima_usd"]),
                    format_monto(row["comision_bs"]),
                ),
            )

    def _clear_agent_view(self) -> None:
        for key in ("total_bs", "total_usd", "comision", "ventas"):
            if key in self.agent_kpis:
                self._set_kpi(self.agent_kpis, key, "—", "")
        (top_value, top_detail) = self.agent_top
        (month_value, month_detail) = self.agent_best_month
        top_value.configure(text="—")
        top_detail.configure(text="Seleccione un asesor")
        month_value.configure(text="—")
        month_detail.configure(text="Seleccione un asesor")
        self.agent_product_chart.set_data([])
        self.agent_period_chart.set_data([], [])
        self.agent_sales_tree.delete(*self.agent_sales_tree.get_children())

    # --------------------------------------------------------------- layout
    def apply_layout(self, compact: bool) -> None:
        self._is_compact = compact
        for host, items, wide_columns, compact_columns in self._grid_groups:
            columns = compact_columns if compact else wide_columns
            self._grid_items(host, items, columns)
