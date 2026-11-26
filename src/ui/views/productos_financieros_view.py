#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from tkinter import messagebox

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    InvalidDataError,
)
from services.empresa_service import EmpresaService
from services.producto_financiero_service import ProductoFinancieroService
from ui.components.ui import (
    Col,
    Panel,
    button,
    checkbox,
    field,
    label,
    panel_title,
    table,
)
from ui.styles.tokens import Color, Space
from ui.views.responsive import ResponsiveView


class ProductosFinancierosView(ResponsiveView):
    """Financial products: company commission per ramo and type."""

    def __init__(self, parent, on_changed=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = ProductoFinancieroService()
        self.empresa_service = EmpresaService()
        self.on_changed = on_changed
        self.productos_cache = []

        self._build_form()
        self._build_table()
        self.refresh()

    def _build_form(self) -> None:
        self.form_panel = Panel(self, scroll=True)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(
            body,
            "Nuevo producto financiero",
            "Lo que la compañía paga sobre la prima, antes del nivel del asesor.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md))

        self.compania_var = ctk.StringVar(value=self.service.COMPANIAS[0])
        self.compania_combo = field(
            body,
            1,
            "Compañía aseguradora",
            kind="combo",
            values=self.service.COMPANIAS,
            variable=self.compania_var,
        )
        self.nombre_prod_entry = field(
            body, 2, "Nombre del producto", placeholder="Opcional"
        )
        self.ramo_entry = field(body, 3, "Ramo", placeholder="Ej: Automóvil, Salud")
        self.tipo_var = ctk.StringVar(value="Individual")
        self.tipo_combo = field(
            body,
            4,
            "Tipo",
            kind="combo",
            values=self.service.TIPOS,
            variable=self.tipo_var,
        )
        self.comision_entry = field(
            body,
            5,
            "Comisión de la compañía (%)",
            placeholder="Ej: 20 o 17.50",
            mono=True,
        )
        label(
            body,
            "Admite dos decimales. El nivel del asesor se aplica después.",
            size=10,
            color=Color.ink3,
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, Space.sm))

        self.activo_var = ctk.BooleanVar(value=True)
        self.activo_check = checkbox(body, "Activo", variable=self.activo_var)
        self.activo_check.grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(0, Space.md)
        )

        self.guardar_btn = button(
            body, "Guardar producto", command=self._guardar, height=36
        )
        self.guardar_btn.grid(row=8, column=0, columnspan=2, sticky="ew")

    def _build_table(self) -> None:
        self.table_panel = Panel(self)
        body = self.table_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        head = panel_title(body, "Productos registrados")
        head.grid(row=0, column=0, sticky="ew", pady=(0, Space.md))

        self.count_label = label(body, "", size=11, color=Color.ink3)
        self.count_label.grid(row=1, column=0, sticky="w", pady=(0, Space.sm))

        columns = [
            Col("id", "ID", 44, "e"),
            Col("compania", "Compañía", 170, stretch=True),
            Col("nombre", "Producto", 150),
            Col("ramo", "Ramo", 130),
            Col("tipo", "Tipo", 90),
            Col("comision", "% compañía", 100, "e"),
            Col("activo", "Activo", 64, "center"),
        ]
        wrap, self.tree = table(body, columns, height=11)
        wrap.grid(row=2, column=0, sticky="nsew")

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="w", pady=(Space.md, 0))
        self.activar_btn = button(
            actions,
            "Activar",
            variant="ghost",
            command=self._activar,
            width=110,
            height=32,
        )
        self.activar_btn.pack(side="left", padx=(0, Space.sm))
        self.desactivar_btn = button(
            actions,
            "Desactivar",
            variant="quiet",
            command=self._desactivar,
            width=110,
            height=32,
        )
        self.desactivar_btn.pack(side="left")

    def refresh(self):
        try:
            self._cargar_empresas()
            self.tree.delete(*self.tree.get_children())
            self.productos_cache = self.service.listar_productos()
            activos = 0
            for p in self.productos_cache:
                if p.activo:
                    activos += 1
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        p.id,
                        p.compania_aseguradora,
                        p.nombre_producto or "",
                        p.ramo,
                        p.tipo,
                        f"{float(p.comision_compania):.2f}%",
                        "Sí" if p.activo else "No",
                    ),
                )
            self.count_label.configure(
                text=f"{len(self.productos_cache)} registros · {activos} activos"
            )
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    def _cargar_empresas(self):
        empresas = self.empresa_service.obtener_empresas_activas()
        values = [e.nombre for e in empresas] or list(self.service.COMPANIAS)
        current = self.compania_var.get()
        self.compania_combo.configure(values=values)
        if current not in values:
            self.compania_var.set(values[0])

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Seleccione un producto financiero")
            return None
        values = self.tree.item(sel[0], "values")
        return int(values[0])

    def _activar(self):
        try:
            pid = self._get_selected_id()
            if pid is None:
                return
            self.service.activar_producto(pid)
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _desactivar(self):
        try:
            pid = self._get_selected_id()
            if pid is None:
                return
            self.service.desactivar_producto(pid)
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _guardar(self):
        try:
            comision = self.comision_entry.get().strip().replace(",", ".")
            self.service.registrar_producto(
                compania_aseguradora=self.compania_var.get(),
                ramo=self.ramo_entry.get(),
                tipo=self.tipo_var.get(),
                comision_compania=comision,
                nombre_producto=self.nombre_prod_entry.get().strip() or None,
                activo=bool(self.activo_var.get()),
            )
            messagebox.showinfo(
                "Producto registrado", "El producto financiero quedó disponible."
            )
            self.nombre_prod_entry.delete(0, "end")
            self.ramo_entry.delete(0, "end")
            self.comision_entry.delete(0, "end")
            self.activo_var.set(True)
            self.refresh()
            if self.on_changed:
                self.on_changed()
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
