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
from services.seguro_service import SeguroService
from ui.components.ui import Col, Panel, button, field, label, panel_title, table
from ui.styles.tokens import Color, Space
from ui.views.responsive import ResponsiveView
from utils.parsers import format_monto, parse_monto


class SegurosView(ResponsiveView):
    """Insurance catalog."""

    def __init__(self, parent, on_changed=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = SeguroService()
        self.empresa_service = EmpresaService()
        self.on_changed = on_changed
        self._empresas_map = {}

        self._build_form()
        self._build_table()
        self.refresh()

    def _build_form(self) -> None:
        self.form_panel = Panel(self, scroll=True)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(
            body,
            "Nuevo seguro",
            "Catálogo de referencia; la comisión es informativa.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md))

        self.codigo_entry = field(body, 1, "Código", placeholder="Opcional")
        self.nombre_entry = field(body, 2, "Nombre")
        self.empresa_combo = field(
            body,
            3,
            "Empresa",
            kind="combo",
            values=["Sin empresa"],
        )
        self.tipo_combo = field(
            body,
            4,
            "Tipo",
            kind="combo",
            values=[
                "Auto",
                "Hogar",
                "Vida",
                "Gastos Médicos",
                "Responsabilidad Civil",
                "Otro",
            ],
        )
        self.prima_entry = field(
            body, 5, "Prima base (Bs.S)", placeholder="0.00", mono=True
        )
        self.comision_entry = field(
            body, 6, "Comisión (%)", placeholder="Ej: 10 o 12.50", mono=True
        )
        self.save_btn = button(body, "Guardar seguro", command=self._guardar, height=36)
        self.save_btn.grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

    def _build_table(self) -> None:
        self.table_panel = Panel(self)
        body = self.table_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, Space.md))
        head.grid_columnconfigure(0, weight=1)
        label(head, "Catálogo", size=15, weight="bold").grid(
            row=0, column=0, sticky="w"
        )
        self.count_label = label(head, "", size=11, color=Color.ink3)
        self.count_label.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.toggle_btn = button(
            head,
            "Activar / desactivar",
            variant="ghost",
            command=self._toggle_activo,
            width=150,
            height=32,
        )
        self.toggle_btn.grid(row=0, column=1, rowspan=2, sticky="e")

        columns = [
            Col("id", "ID", 44, "e"),
            Col("codigo", "Código", 80),
            Col("nombre", "Nombre", 170, stretch=True),
            Col("empresa", "Empresa", 150),
            Col("tipo", "Tipo", 120),
            Col("prima", "Prima base", 110, "e"),
            Col("comision", "Comisión", 90, "e"),
            Col("activo", "Activo", 64, "center"),
        ]
        wrap, self.tree = table(body, columns, height=12)
        wrap.grid(row=2, column=0, sticky="nsew")

    def refresh(self):
        """Reload insurance catalog and active companies."""
        try:
            self._cargar_empresas()
            self.tree.delete(*self.tree.get_children())
            seguros = self.service.listar_seguros()
            activos = 0
            for s in seguros:
                if s.activo:
                    activos += 1
                empresa_nombre = s.empresa.nombre if s.empresa else "—"
                self.tree.insert(
                    "",
                    "end",
                    iid=str(s.id),
                    values=(
                        s.id,
                        s.codigo or "",
                        s.nombre,
                        empresa_nombre,
                        s.tipo or "",
                        format_monto(float(s.prima_base)) if s.prima_base else "—",
                        (
                            f"{float(s.comision_porcentaje):.2f}%"
                            if s.comision_porcentaje
                            else "—"
                        ),
                        "Sí" if s.activo else "No",
                    ),
                )
            self.count_label.configure(
                text=f"{len(seguros)} registros · {activos} activos"
            )
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    def _cargar_empresas(self):
        empresas = self.empresa_service.obtener_empresas_activas()
        values = ["Sin empresa"] + [e.nombre for e in empresas]
        self._empresas_map = {e.nombre: e for e in empresas}
        current = self.empresa_combo.get()
        self.empresa_combo.configure(values=values)
        if current not in values:
            self.empresa_combo.set("Sin empresa")

    def _guardar(self):
        try:
            prima = (
                parse_monto(self.prima_entry.get())
                if self.prima_entry.get().strip()
                else None
            )
            comision = None
            if self.comision_entry.get().strip():
                comision = parse_monto(self.comision_entry.get())
                if comision < 0 or comision > 100:
                    raise InvalidDataError("La comisión debe estar entre 0 y 100")
            empresa = self._empresas_map.get(self.empresa_combo.get())
            self.service.registrar_seguro(
                nombre=self.nombre_entry.get(),
                codigo=self.codigo_entry.get().strip() or None,
                tipo=self.tipo_combo.get(),
                empresa_id=empresa.id if empresa else None,
                prima_base=prima,
                comision_porcentaje=comision,
            )
            messagebox.showinfo("Seguro registrado", "El seguro quedó en el catálogo.")
            for entry in (
                self.codigo_entry,
                self.nombre_entry,
                self.prima_entry,
                self.comision_entry,
            ):
                entry.delete(0, "end")
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _toggle_activo(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selección", "Seleccione un seguro de la tabla.")
            return
        try:
            seguro_id = int(selected[0])
            seguros = self.service.listar_seguros()
            seguro = next((s for s in seguros if s.id == seguro_id), None)
            if seguro is None:
                return
            if seguro.activo:
                self.service.desactivar_seguro(seguro_id)
            else:
                self.service.activar_seguro(seguro_id)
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
