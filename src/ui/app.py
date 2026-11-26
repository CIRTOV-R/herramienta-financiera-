#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path

import customtkinter as ctk

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.config import app_config, db_config
from core.exceptions import FinancialAppException
from services.database import db_service
from ui.components.sidebar import Sidebar
from ui.components.ui import button, label
from ui.styles.theme import AppTheme
from ui.styles.tokens import Color, Space
from ui.views.comisiones_view import ComisionesView
from ui.views.egresos_view import EgresosView
from ui.views.empresas_view import EmpresasView
from ui.views.ingresos_view import IngresosView
from ui.views.ocr_view import OCRView
from ui.views.productos_financieros_view import ProductosFinancierosView
from ui.views.reportes_view import ReporteView
from ui.views.seguros_view import SegurosView
from ui.views.vendedores_view import VendedoresView

SECTIONS = [
    {
        "key": "comisiones",
        "label": "Comisiones",
        "group": "Operación",
        "title": "Comisiones",
        "subtitle": "Prima, comisión de la compañía y nivel del asesor en una sola liquidación.",
    },
    {
        "key": "ocr",
        "label": "Facturas OCR",
        "group": "Operación",
        "title": "Facturas OCR",
        "subtitle": "Lectura local de facturas, revisión manual y registro como egreso.",
    },
    {
        "key": "ingresos",
        "label": "Ingresos",
        "group": "Operación",
        "title": "Ingresos",
        "subtitle": "Todo lo que entra, con filtros por fecha y total del período.",
    },
    {
        "key": "egresos",
        "label": "Egresos",
        "group": "Operación",
        "title": "Egresos",
        "subtitle": "Todo lo que sale, clasificado por categoría y proveedor.",
    },
    {
        "key": "reportes",
        "label": "Reportes",
        "group": "Análisis",
        "title": "Reportes",
        "subtitle": "Ingresos, egresos y métricas de venta con gráficas por período.",
    },
    {
        "key": "empresas",
        "label": "Empresas",
        "group": "Catálogo",
        "title": "Empresas",
        "subtitle": "Aseguradoras y firma de corretaje propia para membretes.",
    },
    {
        "key": "productos",
        "label": "Productos Financieros",
        "group": "Catálogo",
        "title": "Productos Financieros",
        "subtitle": "Qué paga cada compañía sobre la prima, por ramo y tipo.",
    },
    {
        "key": "seguros",
        "label": "Catálogo de Seguros",
        "group": "Catálogo",
        "title": "Catálogo de Seguros",
        "subtitle": "Pólizas disponibles, prima base y comisión de referencia.",
    },
    {
        "key": "vendedores",
        "label": "Asesores",
        "group": "Registro",
        "title": "Asesores",
        "subtitle": "Niveles, porcentajes e historial de cada cambio.",
    },
]


class FinancialApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        AppTheme.configure()

        self.title(app_config.NAME)
        self.geometry(f"{app_config.WINDOW_WIDTH}x{app_config.WINDOW_HEIGHT}")
        self.minsize(app_config.MIN_WIDTH, app_config.MIN_HEIGHT)
        self.configure(fg_color=Color.canvas)

        self._center_window()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._db_ok = False
        self._init_database()

        self._views: dict[str, ctk.CTkFrame] = {}
        self._active_key = "comisiones"
        self._section_map = {s["key"]: s for s in SECTIONS}

        self._build_shell()
        self._build_views()
        self._show("comisiones")

    # --------------------------------------------------------------- database
    def _init_database(self):
        """Initialize database schema. Show warning if unavailable."""
        message = None
        try:
            db_service.initialize_schema()
            self._db_ok = db_service.test_connection()
            if not self._db_ok:
                message = "La prueba de conexión devolvió un error."
        except FinancialAppException as exc:
            self._db_ok = False
            message = str(exc)
        if message:
            self.after(300, lambda msg=message: self._show_db_warning(msg))

    def _show_db_warning(self, message: str):
        from tkinter import messagebox

        self.sidebar.set_db_status(False)
        messagebox.showwarning(
            "Base de datos no disponible",
            "No se pudo conectar a la base de datos local.\n\n"
            f"Detalle: {message}\n\n"
            f"Destino configurado: {db_config.describe()}\n\n"
            "La aplicación se abrirá, pero sin persistencia.",
        )

    def _center_window(self):
        """Size to the configuration, but never larger than the screen."""
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width = min(app_config.WINDOW_WIDTH, screen_w - 40)
        height = min(app_config.WINDOW_HEIGHT, screen_h - 80)
        self.minsize(
            min(app_config.MIN_WIDTH, width), min(app_config.MIN_HEIGHT, height)
        )
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    # ------------------------------------------------------------------ shell
    def _build_shell(self) -> None:
        self.sidebar = Sidebar(self, SECTIONS, self._show, db_ok=self._db_ok)
        self.sidebar.grid(row=0, column=0, sticky="ns")

        content = ctk.CTkFrame(self, fg_color=Color.canvas, corner_radius=0)
        content.grid(row=0, column=1, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(content, fg_color="transparent")
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(Space.xl, Space.xl),
            pady=(Space.xl, Space.md),
        )
        header.grid_columnconfigure(0, weight=1)

        self._eyebrow = label(
            header, "OPERACIÓN", size=10, weight="bold", color=Color.accent
        )
        self._eyebrow.grid(row=0, column=0, sticky="w")
        self._title = label(header, "Comisiones", size=25, weight="bold")
        self._title.grid(row=1, column=0, sticky="w", pady=(2, 2))
        self._subtitle = label(header, "", size=12, color=Color.ink2)
        self._subtitle.grid(row=2, column=0, sticky="w")

        button(
            header,
            "Actualizar",
            variant="ghost",
            width=110,
            height=32,
            command=self._refresh_current,
        ).grid(row=0, column=1, rowspan=3, sticky="e")

        self.view_host = ctk.CTkFrame(content, fg_color="transparent")
        self.view_host.grid(
            row=1, column=0, sticky="nsew", padx=Space.xl, pady=(0, Space.xl)
        )
        self.view_host.grid_columnconfigure(0, weight=1)
        self.view_host.grid_rowconfigure(0, weight=1)

    def _build_views(self) -> None:
        self.comisiones_view = ComisionesView(
            self.view_host, on_venta_registrada=self._on_venta_registrada
        )
        self.empresas_view = EmpresasView(
            self.view_host, on_changed=self._refresh_cross_views
        )
        self.productos_view = ProductosFinancierosView(
            self.view_host, on_changed=self._refresh_cross_views
        )
        self.ocr_view = OCRView(
            self.view_host, on_factura_guardada=self._on_factura_guardada
        )
        self.ingresos_view = IngresosView(self.view_host)
        self.egresos_view = EgresosView(self.view_host)
        self.seguros_view = SegurosView(
            self.view_host, on_changed=self._refresh_cross_views
        )
        self.segups_view = self.seguros_view  # compat
        self.vendedores_view = VendedoresView(
            self.view_host, on_changed=self._refresh_cross_views
        )
        self.reportes_view = ReporteView(self.view_host)

        self._views = {
            "comisiones": self.comisiones_view,
            "empresas": self.empresas_view,
            "productos": self.productos_view,
            "ocr": self.ocr_view,
            "ingresos": self.ingresos_view,
            "egresos": self.egresos_view,
            "reportes": self.reportes_view,
            "seguros": self.seguros_view,
            "vendedores": self.vendedores_view,
        }
        for view in self._views.values():
            view.grid(row=0, column=0, sticky="nsew")

        self._refresh_cross_views()
        self._refresh_ingresos()

    # -------------------------------------------------------------- navigation
    def _show(self, key: str) -> None:
        meta = self._section_map.get(key)
        if meta is None or key not in self._views:
            return
        self._eyebrow.configure(text=meta["group"].upper())
        self._title.configure(text=meta["title"])
        self._subtitle.configure(text=meta["subtitle"])
        self._active_key = key
        self.sidebar.set_active(key)
        self._views[key].tkraise()
        self._refresh_current()

    def _refresh_current(self) -> None:
        view = self._views.get(self._active_key)
        refresh = getattr(view, "refresh", None)
        if callable(refresh):
            try:
                refresh()
            except Exception:
                pass

    # ----------------------------------------------------------- cross-refresh
    def _refresh_cross_views(self):
        """Refresh dependent views after data changes."""
        for view in (
            self.comisiones_view,
            self.egresos_view,
            self.empresas_view,
            self.ocr_view,
            self.productos_view,
            self.reportes_view,
            self.seguros_view,
            self.vendedores_view,
        ):
            try:
                view.refresh()
            except Exception:
                pass

    def _refresh_ingresos(self):
        try:
            self.ingresos_view.refresh()
        except Exception:
            pass

    def _on_venta_registrada(self):
        self._refresh_ingresos()
        self._refresh_cross_views()

    def _on_factura_guardada(self):
        self.egresos_view.refresh()
        self.ingresos_view.refresh()

    def run(self):
        self.mainloop()
