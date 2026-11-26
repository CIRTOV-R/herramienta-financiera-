#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from tkinter import messagebox

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    InvalidDataError,
)
from services.egreso_service import EgresoService
from ui.components.ui import Col, Panel, button, field, label, panel_title, table
from ui.styles.tokens import Color, Space
from ui.views.responsive import ResponsiveView
from utils.parsers import format_monto, parse_fecha, parse_monto


class EgresosView(ResponsiveView):
    """Expenses with category, filters and period total."""

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = EgresoService()
        self._categorias = []

        self._build_form()
        self._build_table()
        self.refresh()

    def _build_form(self) -> None:
        self.form_panel = Panel(self, scroll=True)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(
            body,
            "Nuevo egreso",
            "Gastos de operación; las facturas OCR también pueden crearlos.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md))

        self.concepto_entry = field(body, 1, "Concepto")
        self.categoria_combo = field(body, 2, "Categoría", kind="combo", values=[])
        self.monto_entry = field(body, 3, "Monto (Bs.S)", placeholder="0.00", mono=True)
        self.fecha_entry = field(
            body, 4, "Fecha", placeholder="DD/MM/AAAA · vacío = hoy"
        )
        self.proveedor_entry = field(body, 5, "Proveedor", placeholder="Opcional")
        self.metodo_combo = field(
            body,
            6,
            "Método de pago",
            kind="combo",
            values=["Efectivo", "Transferencia", "Tarjeta", "Cheque", "Otro"],
        )
        self.metodo_combo.set("Transferencia")
        self.save_btn = button(body, "Guardar egreso", command=self._guardar, height=36)
        self.save_btn.grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

    def _build_table(self) -> None:
        self.table_panel = Panel(self)
        body = self.table_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(3, weight=1)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, Space.sm))
        head.grid_columnconfigure(0, weight=1)
        label(head, "Movimientos", size=15, weight="bold").grid(
            row=0, column=0, sticky="w"
        )
        self.count_label = label(head, "", size=11, color=Color.ink3)
        self.count_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        total_box = ctk.CTkFrame(head, fg_color="transparent")
        total_box.grid(row=0, column=1, rowspan=2, sticky="e")
        label(
            total_box, "TOTAL DEL PERÍODO", size=9, weight="bold", color=Color.ink3
        ).grid(row=0, column=0, sticky="e")
        self.total_label = label(
            total_box, format_monto(None), size=20, weight="bold", mono=True
        )
        self.total_label.grid(row=1, column=0, sticky="e")

        filters = ctk.CTkFrame(body, fg_color="transparent")
        filters.grid(row=2, column=0, sticky="ew", pady=(0, Space.sm))
        label(filters, "Desde", size=11, color=Color.ink3).grid(
            row=0, column=0, padx=(0, 4)
        )
        self.filtro_desde = ctk.CTkEntry(
            filters,
            placeholder_text="DD/MM/AAAA",
            width=112,
            height=30,
            corner_radius=6,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=ctk.CTkFont(size=12),
        )
        self.filtro_desde.grid(row=0, column=1, padx=(0, Space.sm))
        label(filters, "Hasta", size=11, color=Color.ink3).grid(
            row=0, column=2, padx=(0, 4)
        )
        self.filtro_hasta = ctk.CTkEntry(
            filters,
            placeholder_text="DD/MM/AAAA",
            width=112,
            height=30,
            corner_radius=6,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=ctk.CTkFont(size=12),
        )
        self.filtro_hasta.grid(row=0, column=3, padx=(0, Space.sm))
        self.filtrar_btn = button(
            filters,
            "Filtrar",
            variant="ghost",
            command=self._filtrar,
            width=76,
            height=30,
        )
        self.filtrar_btn.grid(row=0, column=4, padx=(0, Space.xs))
        self.limpiar_btn = button(
            filters,
            "Limpiar",
            variant="quiet",
            command=self._limpiar_filtro,
            width=76,
            height=30,
        )
        self.limpiar_btn.grid(row=0, column=5)

        columns = [
            Col("id", "ID", 44, "e"),
            Col("concepto", "Concepto", 190, stretch=True),
            Col("categoria", "Categoría", 120),
            Col("monto", "Monto", 110, "e"),
            Col("fecha", "Fecha", 100, "center"),
            Col("proveedor", "Proveedor", 140),
        ]
        wrap, self.tree = table(body, columns, height=13)
        wrap.grid(row=3, column=0, sticky="nsew")

    def refresh(self, fecha_inicio=None, fecha_fin=None):
        """Reload expenses and categories."""
        try:
            self._categorias = self.service.obtener_categorias()
            self.categoria_combo.configure(
                values=[c.nombre for c in self._categorias] or ["(sin categorías)"]
            )
            if self._categorias:
                self.categoria_combo.set(self._categorias[0].nombre)

            self.tree.delete(*self.tree.get_children())
            egresos = self.service.listar_egresos(fecha_inicio, fecha_fin)
            cat_names = {c.id: c.nombre for c in self._categorias}
            for e in egresos:
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        e.id,
                        e.concepto,
                        cat_names.get(e.categoria_id, "") if e.categoria_id else "",
                        format_monto(float(e.monto)),
                        e.fecha,
                        e.proveedor or "",
                    ),
                )
            total = round(sum(float(e.monto) for e in egresos), 2)
            self.total_label.configure(text=format_monto(total))
            self.count_label.configure(text=f"{len(egresos)} movimientos registrados")
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    def _filtrar(self):
        try:
            desde = (
                parse_fecha(self.filtro_desde.get())
                if self.filtro_desde.get().strip()
                else None
            )
            hasta = (
                parse_fecha(self.filtro_hasta.get())
                if self.filtro_hasta.get().strip()
                else None
            )
            if desde and hasta:
                self.refresh(desde, hasta)
            elif desde or hasta:
                messagebox.showwarning(
                    "Filtro", "Indique ambas fechas (Desde y Hasta)."
                )
            else:
                self.refresh()
        except InvalidDataError as e:
            messagebox.showerror("Error", str(e))

    def _limpiar_filtro(self):
        self.filtro_desde.delete(0, "end")
        self.filtro_hasta.delete(0, "end")
        self.refresh()

    def _guardar(self):
        try:
            monto = parse_monto(self.monto_entry.get())
            fecha = (
                parse_fecha(self.fecha_entry.get())
                if self.fecha_entry.get().strip()
                else None
            )
            categoria_id = None
            if self._categorias:
                selected = self.categoria_combo.get()
                for c in self._categorias:
                    if c.nombre == selected:
                        categoria_id = c.id
                        break
            self.service.registrar_egreso(
                concepto=self.concepto_entry.get(),
                monto=monto,
                categoria_id=categoria_id,
                fecha=fecha,
                metodo_pago=self.metodo_combo.get(),
                proveedor=self.proveedor_entry.get().strip() or None,
            )
            messagebox.showinfo("Egreso registrado", "El movimiento quedó guardado.")
            self.concepto_entry.delete(0, "end")
            self.monto_entry.delete(0, "end")
            self.fecha_entry.delete(0, "end")
            self.proveedor_entry.delete(0, "end")
            self.refresh()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def apply_layout(self, compact: bool) -> None:
        if compact:
            self._stack(
                self.form_panel, self.table_panel, top_weight=1, bottom_weight=1
            )
        else:
            self._side_by_side(
                self.form_panel, self.table_panel, left_weight=2, right_weight=3
            )
