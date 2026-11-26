#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Optional

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    InvalidDataError,
    OCRProcessingError,
)
from services.egreso_service import EgresoService
from services.factura_service import FacturaService
from ui.components.ui import Panel, button, checkbox, field, label, panel_title
from ui.styles.tokens import Color, Space
from ui.views.responsive import ResponsiveView
from utils.parsers import parse_fecha, parse_monto


class OCRView(ResponsiveView):
    """Local invoice OCR with manual review."""

    def __init__(self, parent, on_factura_guardada=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = FacturaService()
        self.egreso_service = EgresoService()
        self.on_factura_guardada = on_factura_guardada
        self.current_image_path: Optional[str] = None
        self._categorias = []

        self._build_source()
        self._build_data()
        self.refresh()

    # ----------------------------------------------------------------- source
    def _build_source(self) -> None:
        self.image_panel = Panel(self)
        body = self.image_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        panel_title(
            body,
            "Carga de factura",
            "El texto se extrae en este equipo; nada sale a internet.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, Space.md))

        self.drop = ctk.CTkFrame(
            body,
            fg_color=Color.inset,
            corner_radius=10,
            border_width=1,
            border_color=Color.rule,
        )
        self.drop.grid(row=2, column=0, sticky="nsew", pady=(0, Space.md))
        self.drop.grid_columnconfigure(0, weight=1)
        self.drop.grid_rowconfigure((0, 1, 2), weight=1)

        label(
            self.drop,
            "Seleccione una imagen de factura",
            size=12,
            color=Color.ink2,
        ).grid(row=0, column=0, pady=(Space.xl, Space.xs))
        self.image_label = label(
            self.drop,
            "No hay imagen seleccionada",
            size=11,
            color=Color.ink3,
            wraplength=280,
        )
        self.image_label.grid(row=1, column=0, padx=Space.lg, pady=(0, Space.md))

        self.select_btn = button(
            self.drop,
            "Elegir imagen",
            variant="ghost",
            command=self._select_image,
            width=170,
            height=34,
        )
        self.select_btn.grid(row=2, column=0, pady=(0, Space.lg))

        self.process_btn = button(
            body,
            "Procesar con OCR",
            variant="ghost",
            command=self._process_ocr,
            height=36,
            state="disabled",
        )
        self.process_btn.grid(row=3, column=0, sticky="ew")

        label(
            body,
            "Formatos: JPG, PNG, BMP, TIFF. Revise siempre los datos.",
            size=10,
            color=Color.ink3,
        ).grid(row=4, column=0, sticky="w", pady=(Space.sm, 0))

    # ------------------------------------------------------------------- data
    def _build_data(self) -> None:
        self.data_panel = Panel(self, scroll=True)
        body = self.data_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(
            body,
            "Datos extraídos",
            "Editables: el OCR propone, usted confirma.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md))

        self.monto_entry = field(
            body, 1, "Monto total (Bs.S)", placeholder="0.00", mono=True
        )
        self.iva_entry = field(body, 2, "IVA (Bs.S)", placeholder="0.00", mono=True)
        self.base_entry = field(
            body, 3, "Base imponible (Bs.S)", placeholder="0.00", mono=True
        )
        self.exento_entry = field(
            body, 4, "Exento (Bs.S)", placeholder="0.00", mono=True
        )
        self.empresa_entry = field(body, 5, "Empresa emisora")
        self.fecha_entry = field(body, 6, "Fecha", placeholder="DD/MM/AAAA")
        self.num_entry = field(body, 7, "Número de factura", placeholder="Opcional")
        self.rfc_entry = field(body, 8, "RFC emisor", placeholder="Opcional")

        ctk.CTkFrame(body, fg_color=Color.rule_soft, height=1).grid(
            row=9, column=0, columnspan=2, sticky="ew", pady=Space.md
        )

        self.vincular_var = ctk.BooleanVar(value=True)
        self.vincular_check = checkbox(
            body, "Registrar también como egreso", variable=self.vincular_var
        )
        self.vincular_check.grid(row=10, column=0, columnspan=2, sticky="w")
        self.categoria_combo = field(
            body, 11, "Categoría del egreso", kind="combo", values=[]
        )

        self.save_btn = button(
            body, "Guardar factura", command=self._save_invoice, height=36
        )
        self.save_btn.grid(
            row=12, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

    def refresh(self):
        """Load expense categories."""
        try:
            self._categorias = self.egreso_service.obtener_categorias()
            names = [c.nombre for c in self._categorias]
            self.categoria_combo.configure(values=names or ["(sin categorías)"])
            if names:
                self.categoria_combo.set(names[0])
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    # ---------------------------------------------------------------- actions
    def _select_image(self):
        filetypes = (
            ("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff *.gif"),
            ("All files", "*.*"),
        )
        filename = filedialog.askopenfilename(
            title="Seleccionar imagen de factura", filetypes=filetypes
        )
        if filename:
            self.current_image_path = filename
            self.image_label.configure(text=Path(filename).name, text_color=Color.ink)
            self.process_btn.configure(state="normal")

    def _process_ocr(self):
        if not self.current_image_path:
            messagebox.showerror("Error", "No hay imagen seleccionada")
            return
        try:
            data = self.service.procesar_imagen(self.current_image_path)

            def fill(entry, value):
                entry.delete(0, "end")
                if value is not None:
                    entry.insert(0, value)

            if data.get("monto_total"):
                fill(self.monto_entry, f"{data['monto_total']:.2f}")
            if data.get("iva"):
                fill(self.iva_entry, f"{data['iva']:.2f}")
            if data.get("base_imponible"):
                fill(self.base_entry, f"{data['base_imponible']:.2f}")
            if data.get("exento"):
                fill(self.exento_entry, f"{data['exento']:.2f}")
            fill(self.empresa_entry, data.get("empresa_emisora"))
            if data.get("fecha_factura"):
                fill(self.fecha_entry, data["fecha_factura"].strftime("%d/%m/%Y"))
            fill(self.num_entry, data.get("numero_factura"))
            fill(self.rfc_entry, data.get("rfc_emisor"))

            messagebox.showinfo(
                "OCR completado",
                "Datos extraídos. Revise y corrija cualquier campo antes de guardar.",
            )
        except OCRProcessingError as e:
            messagebox.showerror(
                "Error OCR", f"{e}\n\nPuede ingresar los datos manualmente."
            )

    def _save_invoice(self):
        try:
            monto_total = (
                parse_monto(self.monto_entry.get())
                if self.monto_entry.get().strip()
                else None
            )
            iva = (
                parse_monto(self.iva_entry.get())
                if self.iva_entry.get().strip()
                else None
            )
            base = (
                parse_monto(self.base_entry.get())
                if self.base_entry.get().strip()
                else None
            )
            exento = (
                parse_monto(self.exento_entry.get())
                if self.exento_entry.get().strip()
                else None
            )
            fecha = (
                parse_fecha(self.fecha_entry.get())
                if self.fecha_entry.get().strip()
                else None
            )

            categoria_id = None
            if self._categorias and self.vincular_var.get():
                selected = self.categoria_combo.get()
                for c in self._categorias:
                    if c.nombre == selected:
                        categoria_id = c.id
                        break

            self.service.guardar_factura(
                monto_total=monto_total,
                empresa_emisora=self.empresa_entry.get(),
                fecha_factura=fecha,
                iva=iva,
                exento=exento,
                base_imponible=base,
                numero_factura=self.num_entry.get().strip() or None,
                rfc_emisor=self.rfc_entry.get().strip() or None,
                ruta_imagen=self.current_image_path,
                usuario_editado=True,
                vincular_egreso=self.vincular_var.get(),
                categoria_egreso_id=categoria_id,
            )
            messagebox.showinfo("Factura guardada", "La factura quedó registrada.")
            self._clear_fields()
            if self.on_factura_guardada:
                self.on_factura_guardada()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _clear_fields(self):
        for entry in (
            self.monto_entry,
            self.iva_entry,
            self.base_entry,
            self.exento_entry,
            self.empresa_entry,
            self.fecha_entry,
            self.num_entry,
            self.rfc_entry,
        ):
            entry.delete(0, "end")
        self.current_image_path = None
        self.image_label.configure(
            text="No hay imagen seleccionada", text_color=Color.ink3
        )
        self.process_btn.configure(state="disabled")

    def apply_layout(self, compact: bool) -> None:
        if compact:
            self._stack(
                self.image_panel, self.data_panel, top_weight=1, bottom_weight=1
            )
        else:
            self._side_by_side(
                self.image_panel, self.data_panel, left_weight=2, right_weight=3
            )
