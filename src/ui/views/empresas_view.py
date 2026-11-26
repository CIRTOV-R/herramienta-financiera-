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
from ui.styles.tokens import Color, Fonts, Space
from ui.views.responsive import ResponsiveView


class EmpresasView(ResponsiveView):
    """Insurance companies and the brokerage firm profile."""

    def __init__(self, parent, on_changed=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = EmpresaService()
        self.on_changed = on_changed
        self.empresas_cache = []
        self._editing_id = None

        self._build_form()
        self._build_table()
        self.refresh()

    # ------------------------------------------------------------------- form
    def _build_form(self) -> None:
        self.form_panel = Panel(self, scroll=True)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)

        self.form_title = panel_title(
            body,
            "Nueva empresa",
            "Aseguradoras y datos de la firma de corretaje.",
        )
        self.form_title.grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md)
        )

        self.nombre_entry = field(body, 1, "Nombre / razón social")
        self.rfc_entry = field(body, 2, "RIF / identificación fiscal")
        self.telefono_entry = field(body, 3, "Teléfono", placeholder="Opcional")
        self.email_entry = field(body, 4, "Correo electrónico", placeholder="Opcional")
        self.direccion_entry = field(body, 5, "Dirección fiscal", placeholder="Opcional")

        self.propia_var = ctk.BooleanVar(value=False)
        self.propia_check = checkbox(
            body,
            "Empresa propia / firma de corretaje",
            variable=self.propia_var,
        )
        self.propia_check.grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(Space.xs, Space.md)
        )

        self.guardar_btn = button(
            body, "Guardar empresa", command=self._guardar, height=36
        )
        self.guardar_btn.grid(row=7, column=0, columnspan=2, sticky="ew")

        self.cancelar_btn = button(
            body,
            "Cancelar edición",
            variant="ghost",
            command=self._cancelar_edicion,
            height=34,
        )
        self.cancelar_btn.grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(Space.sm, 0)
        )
        self.cancelar_btn.grid_remove()

    # ------------------------------------------------------------------ table
    def _build_table(self) -> None:
        self.table_panel = Panel(self)
        body = self.table_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(3, weight=1)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", pady=(0, Space.md))
        head.grid_columnconfigure(0, weight=1)
        label(head, "Empresas registradas", size=15, weight="bold").grid(
            row=0, column=0, sticky="w"
        )
        self.count_label = label(head, "", size=11, color=Color.ink3)
        self.count_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        search_row = ctk.CTkFrame(body, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", pady=(0, Space.sm))
        search_row.grid_columnconfigure(0, weight=1)
        self.search_entry = ctk.CTkEntry(
            search_row,
            placeholder_text="Buscar por nombre…",
            height=32,
            corner_radius=6,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=Fonts.ui(12),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh())
        button(
            search_row,
            "Limpiar",
            variant="quiet",
            command=self._limpiar_busqueda,
            width=84,
            height=32,
        ).grid(row=0, column=1, padx=(Space.sm, 0))

        self.summary_label = label(body, "", size=11, color=Color.ink3)
        self.summary_label.grid(row=2, column=0, sticky="w", pady=(0, Space.sm))

        columns = [
            Col("id", "ID", 44, "e"),
            Col("nombre", "Nombre / razón social", 210, "w", stretch=True),
            Col("rif", "RIF", 120),
            Col("telefono", "Teléfono", 110),
            Col("email", "Correo", 160),
            Col("propia", "Propia", 64, "center"),
            Col("activo", "Activa", 64, "center"),
        ]
        wrap, self.tree = table(body, columns, height=11)
        wrap.grid(row=3, column=0, sticky="nsew")

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="w", pady=(Space.md, 0))
        button(
            actions,
            "Editar",
            variant="ghost",
            command=self._editar,
            width=100,
            height=32,
        ).pack(side="left", padx=(0, Space.sm))
        button(
            actions,
            "Activar / desactivar",
            variant="quiet",
            command=self._toggle_activo,
            width=150,
            height=32,
        ).pack(side="left", padx=(0, Space.sm))
        button(
            actions,
            "Eliminar",
            variant="danger",
            command=self._eliminar,
            width=100,
            height=32,
        ).pack(side="left")

    # ------------------------------------------------------------------- data
    def refresh(self):
        try:
            self.tree.delete(*self.tree.get_children())
            self.empresas_cache = self.service.listar_empresas(
                busqueda=self.search_entry.get()
            )
            activas = 0
            propia = None
            for empresa in self.empresas_cache:
                if empresa.activo:
                    activas += 1
                if empresa.es_propia:
                    propia = empresa.nombre
                self.tree.insert(
                    "",
                    "end",
                    iid=str(empresa.id),
                    values=(
                        empresa.id,
                        empresa.nombre,
                        empresa.rfc or "—",
                        empresa.telefono or "—",
                        empresa.email or "—",
                        "Sí" if empresa.es_propia else "No",
                        "Sí" if empresa.activo else "No",
                    ),
                )
            self.count_label.configure(
                text=f"{len(self.empresas_cache)} registros · {activas} activas"
            )
            self.summary_label.configure(
                text=(
                    f"Firma de corretaje: {propia}"
                    if propia
                    else "Sin firma de corretaje configurada"
                )
            )
        except (DatabaseConnectionError, DatabaseOperationError):
            self.count_label.configure(text="Sin conexión a la base de datos")

    def _limpiar_busqueda(self):
        self.search_entry.delete(0, "end")
        self.refresh()

    def _get_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "Selección", "Seleccione una empresa de la tabla."
            )
            return None
        empresa_id = int(selected[0])
        return next(
            (e for e in self.empresas_cache if e.id == empresa_id), None
        )

    def _set_entry(self, entry, text: str):
        entry.delete(0, "end")
        if text:
            entry.insert(0, text)

    def _limpiar_formulario(self):
        for entry in (
            self.nombre_entry,
            self.rfc_entry,
            self.telefono_entry,
            self.email_entry,
            self.direccion_entry,
        ):
            entry.delete(0, "end")
        self.propia_var.set(False)
        self._editing_id = None
        self.form_title.grid_columnconfigure(0, weight=1)
        self.guardar_btn.configure(text="Guardar empresa")
        self.cancelar_btn.grid_remove()

    def _cancelar_edicion(self):
        self._limpiar_formulario()

    def _editar(self):
        empresa = self._get_selected()
        if empresa is None:
            return
        self._editing_id = empresa.id
        self._set_entry(self.nombre_entry, empresa.nombre)
        self._set_entry(self.rfc_entry, empresa.rfc or "")
        self._set_entry(self.telefono_entry, empresa.telefono or "")
        self._set_entry(self.email_entry, empresa.email or "")
        self._set_entry(self.direccion_entry, empresa.direccion or "")
        self.propia_var.set(bool(empresa.es_propia))
        self.guardar_btn.configure(text="Actualizar empresa")
        self.cancelar_btn.grid()

    def _guardar(self):
        data = {
            "nombre": self.nombre_entry.get(),
            "rfc": self.rfc_entry.get(),
            "telefono": self.telefono_entry.get(),
            "email": self.email_entry.get(),
            "direccion": self.direccion_entry.get(),
            "es_propia": bool(self.propia_var.get()),
        }
        try:
            if self._editing_id is None:
                self.service.crear_empresa(data)
                mensaje = "La empresa quedó registrada."
            else:
                self.service.actualizar_empresa(self._editing_id, data)
                mensaje = "Los datos de la empresa quedaron actualizados."
            messagebox.showinfo("Empresa guardada", mensaje)
            self._limpiar_formulario()
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _toggle_activo(self):
        empresa = self._get_selected()
        if empresa is None:
            return
        try:
            if empresa.activo:
                self.service.desactivar_empresa(empresa.id)
            else:
                self.service.activar_empresa(empresa.id)
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _eliminar(self):
        empresa = self._get_selected()
        if empresa is None:
            return
        if not messagebox.askyesno(
            "Eliminar empresa",
            f"¿Eliminar definitivamente «{empresa.nombre}»?",
        ):
            return
        try:
            self.service.eliminar_empresa(empresa.id)
            messagebox.showinfo("Empresa eliminada", "El registro fue eliminado.")
            if self._editing_id == empresa.id:
                self._limpiar_formulario()
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    # ----------------------------------------------------------------- layout
    def apply_layout(self, compact: bool) -> None:
        if compact:
            self._stack(
                self.form_panel, self.table_panel, top_weight=1, bottom_weight=1
            )
        else:
            self._side_by_side(
                self.form_panel, self.table_panel, left_weight=2, right_weight=3
            )
