#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from datetime import date
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    FinancialAppException,
    InvalidDataError,
)
from services.pdf_service import ComisionPDFService
from services.venta_service import VentaService, calcular_diferenciales_cadena
from ui.components.ui import LevelChip, Panel, button, checkbox, field, label
from ui.styles.tokens import Color, Fonts, Space
from ui.views.responsive import ResponsiveView
from utils.parsers import format_monto, parse_fecha, parse_monto


class ComisionesView(ResponsiveView):
    """Sales and commissions: Producto Financiero + advisor level."""

    def __init__(self, parent, on_venta_registrada=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = VentaService()
        self.pdf_service = ComisionPDFService()
        self.on_venta_registrada = on_venta_registrada
        self._ultima_venta_id = None
        self._preview_data = None
        self._vendedores = []
        self._red_vendedores = []
        self._red_map = {}
        self._productos = []
        self._producto_map = {}
        self._vend_map = {}
        self.moneda_bs_var = ctk.BooleanVar(value=True)
        self.moneda_usd_var = ctk.BooleanVar(value=False)

        self._build_form()
        self._build_receipt()
        self._apply_moneda_mode("BS")
        self.refresh()

    # ------------------------------------------------------------------- form
    def _build_form(self) -> None:
        self.form_panel = Panel(self, scroll=True)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)

        label(body, "Nueva comisión", size=15, weight="bold").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        label(
            body,
            "La prima y el producto definen el monto; el nivel define el reparto.",
            size=11,
            color=Color.ink3,
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, Space.lg))

        self.vendedor_combo = field(
            body,
            2,
            "Asesor",
            kind="combo",
            command=self._on_asesor_change,
        )

        info_row = ctk.CTkFrame(body, fg_color="transparent")
        info_row.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, Space.sm))
        self.asesor_chip = LevelChip(info_row, "—")
        self.asesor_chip.pack(side="left")
        self.asesor_info_label = label(
            info_row, "Sin asesores activos", size=11, color=Color.ink3
        )
        self.asesor_info_label.pack(side="left", padx=(Space.sm, 0))

        self.producto_combo = field(
            body,
            4,
            "Producto financiero",
            kind="combo",
            command=self._on_producto_change,
        )
        self.producto_info_label = label(body, "", size=11, color=Color.ink3)
        self.producto_info_label.grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(0, Space.sm)
        )

        self.prima_entry = field(
            body, 6, "Prima total (Bs.S)", placeholder="0.00", mono=True
        )
        self.prima_entry.bind("<KeyRelease>", self._calcular_preview)
        self.prima_entry.bind("<FocusOut>", self._calcular_preview)

        moneda_row = ctk.CTkFrame(body, fg_color="transparent")
        moneda_row.grid(
            row=6, column=2, sticky="w", padx=(Space.sm, 0), pady=(0, Space.xs)
        )
        self.moneda_bs_check = checkbox(
            moneda_row,
            "Bs.S",
            variable=self.moneda_bs_var,
            command=self._on_moneda_bs,
        )
        self.moneda_bs_check.pack(side="left")
        self.moneda_usd_check = checkbox(
            moneda_row,
            "USD",
            variable=self.moneda_usd_var,
            command=self._on_moneda_usd,
        )
        self.moneda_usd_check.pack(side="left", padx=(Space.sm, 0))

        self.prima_usd_entry = field(
            body, 7, "Prima total (USD)", placeholder="0.00", mono=True
        )
        self.prima_usd_entry.bind("<KeyRelease>", self._calcular_preview)
        self.prima_usd_entry.bind("<FocusOut>", self._calcular_preview)

        self.tasa_entry = field(
            body, 8, "Tasa del día (Bs.S por USD)", placeholder="0.00", mono=True
        )
        self.tasa_entry.bind("<KeyRelease>", self._calcular_preview)
        self.tasa_entry.bind("<FocusOut>", self._calcular_preview)

        self.fecha_entry = field(
            body, 9, "Fecha", placeholder="DD/MM/AAAA · vacío = hoy"
        )
        self.poliza_entry = field(body, 10, "Número de póliza", placeholder="Opcional")
        self.obs_entry = field(body, 11, "Observaciones", placeholder="Opcional")

        self.registrar_btn = ctk.CTkButton(
            body,
            text="Registrar comisión",
            command=self._registrar,
            height=38,
            corner_radius=6,
            fg_color=Color.accent,
            hover_color=Color.accent_hover,
            text_color=Color.panel,
            font=Fonts.ui(13, "bold"),
        )
        self.registrar_btn.grid(
            row=12, column=0, columnspan=2, sticky="ew", pady=(Space.lg, 0)
        )

    # ---------------------------------------------------------------- receipt
    def _build_receipt(self) -> None:
        self.receipt_panel = Panel(self, fg_color=Color.panel_alt, scroll=True)
        body = self.receipt_panel.body
        body.grid_columnconfigure(1, weight=1)

        label(body, "LIQUIDACIÓN", size=10, weight="bold", color=Color.accent).grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        label(body, "Recibo de comisión", size=20, weight="bold").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(2, 0)
        )
        label(
            body, "Se guarda con trazabilidad para reporte", size=10, color=Color.ink3
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(2, Space.md))
        ctk.CTkFrame(body, fg_color=Color.rule, height=1).grid(
            row=3, column=0, columnspan=2, sticky="ew"
        )

        self.prima_label_res = self._receipt_row(body, 4, "Prima total (Bs.S)")
        self.prima_usd_label_res = self._receipt_row(body, 5, "Prima total (USD)")
        self.tasa_label_res = self._receipt_row(body, 6, "Tasa del día")
        self.compania_pct_label_res = self._receipt_row(
            body, 7, "Comisión de la compañía"
        )
        self.nivel_label_res = self._receipt_row(body, 8, "Nivel del asesor")
        self.efectivo_label_res = self._receipt_row(body, 9, "Porcentaje efectivo")

        double = ctk.CTkFrame(body, fg_color="transparent")
        double.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0))
        for i in range(2):
            ctk.CTkFrame(double, fg_color=Color.ink, height=1).grid(
                row=i, column=0, sticky="ew", pady=(0, 2)
            )
        double.grid_columnconfigure(0, weight=1)

        label(
            body, "COMISIÓN AL ASESOR", size=10, weight="bold", color=Color.ink3
        ).grid(row=11, column=0, columnspan=2, sticky="w", pady=(Space.sm, 0))
        self.comision_label_res = label(
            body, format_monto(None), size=25, weight="bold", mono=True, anchor="e"
        )
        self.comision_label_res.grid(
            row=12, column=0, columnspan=2, sticky="ew", pady=(0, Space.md)
        )

        self.formula_label = label(body, "", size=10, color=Color.ink3, mono=True)
        self.formula_label.grid(row=13, column=0, columnspan=2, sticky="w")

        label(
            body, "DIFERENCIALES EN LA RED", size=10, weight="bold", color=Color.accent
        ).grid(row=14, column=0, columnspan=2, sticky="w", pady=(Space.md, 0))
        self.diferenciales_label = label(
            body,
            "Sin superiores con diferencial",
            size=10,
            color=Color.ink3,
            justify="left",
            anchor="w",
        )
        self.diferenciales_label.grid(
            row=15, column=0, columnspan=2, sticky="ew", pady=(2, 0)
        )

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.grid(row=16, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0))
        actions.grid_columnconfigure((0, 1), weight=1)
        self.pdf_btn = button(
            actions,
            "Generar PDF",
            command=self._generar_pdf,
            height=36,
        )
        self.pdf_btn.grid(row=0, column=0, sticky="ew", padx=(0, Space.xs))
        self.report_btn = button(
            actions,
            "Reporte del período",
            variant="ghost",
            command=self._exportar_reporte,
            height=36,
        )
        self.report_btn.grid(row=0, column=1, sticky="ew", padx=(Space.xs, 0))

        self._receipt_sep = ctk.CTkFrame(body, fg_color=Color.rule_soft, height=1)
        self._receipt_sep.grid(
            row=17, column=0, columnspan=2, sticky="ew", pady=(Space.md, Space.sm)
        )
        label(
            body,
            "Firma local · sin conexión a servicios externos",
            size=10,
            color=Color.ink3,
        ).grid(row=18, column=0, columnspan=2, sticky="w")

        body.grid_rowconfigure(19, weight=1)

    def _receipt_row(self, parent, row: int, text: str) -> ctk.CTkLabel:
        label(parent, text, size=12, color=Color.ink2).grid(
            row=row, column=0, sticky="w", pady=3
        )
        value = label(parent, format_monto(None), size=13, mono=True, anchor="e")
        value.grid(row=row, column=1, sticky="e", pady=3)
        return value

    # ------------------------------------------------------------------- data
    def refresh(self):
        try:
            self._vendedores = self.service.obtener_vendedores()
            self._red_vendedores = self.service.obtener_vendedores(
                incluir_inactivos=True
            )
            self._productos = self.service.obtener_productos_financieros()
        except (DatabaseConnectionError, DatabaseOperationError):
            self.vendedor_combo.set("SIN CONEXIÓN A BD")
            self.producto_combo.set("SIN CONEXIÓN A BD")
            self._vendedores, self._red_vendedores, self._productos = [], [], []
            return
        self._red_map = {v.id: v for v in self._red_vendedores}
        self._fill_combos()

    def _fill_combos(self):
        vend_strs = []
        self._vend_map = {}
        for v in self._vendedores:
            text = f"{v.nombre_completo} · {v.nivel}"
            vend_strs.append(text)
            self._vend_map[text] = v
        self.vendedor_combo.configure(values=vend_strs or ["(sin asesores activos)"])
        if vend_strs:
            if self.vendedor_combo.get() not in vend_strs:
                self.vendedor_combo.set(vend_strs[0])
            self._on_asesor_change(self.vendedor_combo.get())
        else:
            self.asesor_chip.set("—")
            self.asesor_info_label.configure(text="Sin asesores activos")

        prod_strs = []
        self._producto_map = {}
        for p in self._productos:
            text = f"{p.compania_aseguradora} · {p.ramo} · {p.tipo}"
            prod_strs.append(text)
            self._producto_map[text] = p
        self.producto_combo.configure(
            values=prod_strs or ["(sin productos financieros activos)"]
        )
        if prod_strs:
            if self.producto_combo.get() not in prod_strs:
                self.producto_combo.set(prod_strs[0])
            self._on_producto_change(self.producto_combo.get())
        else:
            self.producto_info_label.configure(text="Sin productos financieros activos")
        self._calcular_preview()

    def _on_asesor_change(self, choice=None):
        v = self._vend_map.get(self.vendedor_combo.get())
        if v is None:
            self.asesor_chip.set("—")
            self.asesor_info_label.configure(text="Seleccione un asesor")
            self.nivel_label_res.configure(text="—")
            return
        self.asesor_chip.set(v.nivel, float(v.porcentaje_nivel))
        self.asesor_info_label.configure(
            text=f"Retiene {float(v.porcentaje_nivel):.2f}% de lo que paga la compañía"
        )
        self.nivel_label_res.configure(
            text=f"{v.nivel} · {float(v.porcentaje_nivel):.2f}%"
        )
        self._calcular_preview()

    def _on_producto_change(self, choice=None):
        p = self._producto_map.get(self.producto_combo.get())
        if p is None:
            self.producto_info_label.configure(text="Seleccione un producto financiero")
            self.compania_pct_label_res.configure(text="—")
            return
        self.producto_info_label.configure(
            text=f"{p.compania_aseguradora} · {p.ramo} · {p.tipo}"
        )
        self.compania_pct_label_res.configure(text=f"{float(p.comision_compania):.2f}%")
        self._calcular_preview()

    # ---------------------------------------------------------------- moneda
    def _on_moneda_bs(self):
        if self.moneda_bs_var.get():
            self.moneda_usd_var.set(False)
            self._apply_moneda_mode("BS")
        else:
            self.moneda_bs_var.set(True)

    def _on_moneda_usd(self):
        if self.moneda_usd_var.get():
            self.moneda_bs_var.set(False)
            self._apply_moneda_mode("USD")
        else:
            self.moneda_usd_var.set(True)

    def _apply_moneda_mode(self, moneda: str):
        is_usd = moneda == "USD"
        self.prima_entry.configure(state="disabled" if is_usd else "normal")
        self.prima_usd_entry.configure(state="normal" if is_usd else "disabled")
        self.tasa_entry.configure(state="normal")
        self._calcular_preview()

    def _set_entry(self, entry, text: str):
        disabled = (
            entry is self.prima_entry and self.moneda_usd_var.get()
        ) or (
            entry is self.prima_usd_entry and not self.moneda_usd_var.get()
        )
        entry.configure(state="normal")
        entry.delete(0, "end")
        if text:
            entry.insert(0, text)
        entry.configure(state="disabled" if disabled else "normal")

    # ---------------------------------------------------------------- preview
    def _cadena_preview(self, asesor):
        cadena = []
        vistos = {asesor.id}
        actual = self._red_map.get(asesor.id)
        while actual is not None and actual.asesor_superior_id is not None:
            if actual.asesor_superior_id in vistos:
                break
            superior = self._red_map.get(actual.asesor_superior_id)
            if superior is None:
                break
            cadena.append(superior)
            vistos.add(superior.id)
            actual = superior
        return cadena

    def _calcular_preview(self, event=None):
        try:
            p = self._producto_map.get(self.producto_combo.get())
            v = self._vend_map.get(self.vendedor_combo.get())
            if p is None or v is None:
                self._reset_preview()
                return
            comision_compania = float(p.comision_compania)
            pct_nivel = float(v.porcentaje_nivel)
            if pct_nivel <= 0:
                self._reset_preview()
                return

            tasa = None
            if self.tasa_entry.get().strip():
                tasa = parse_monto(self.tasa_entry.get())
                if tasa <= 0:
                    self._reset_preview()
                    return

            usd = None
            if self.moneda_usd_var.get():
                if not self.prima_usd_entry.get().strip():
                    self._set_entry(self.prima_entry, "")
                    self._reset_preview()
                    return
                usd = parse_monto(self.prima_usd_entry.get())
                if usd <= 0 or tasa is None:
                    self._set_entry(self.prima_entry, "")
                    self._reset_preview()
                    return
                prima = round(usd * tasa, 2)
                self._set_entry(self.prima_entry, f"{prima:.2f}")
            else:
                if not self.prima_entry.get().strip():
                    self._reset_preview()
                    return
                prima = parse_monto(self.prima_entry.get())
                if prima <= 0:
                    self._reset_preview()
                    return
                if tasa:
                    usd = round(prima / tasa, 2)
                    self._set_entry(self.prima_usd_entry, f"{usd:.2f}")
                else:
                    self._set_entry(self.prima_usd_entry, "")

            pct_efectivo = round(comision_compania * pct_nivel / 100.0, 4)
            comision_asesor = round(prima * pct_efectivo / 100.0, 2)

            self.prima_label_res.configure(text=format_monto(prima))
            self.prima_usd_label_res.configure(
                text=f"USD {usd:,.2f}" if usd is not None else "—"
            )
            self.tasa_label_res.configure(
                text=f"{tasa:,.2f} Bs.S/USD" if tasa else "—"
            )
            self.compania_pct_label_res.configure(text=f"{comision_compania:.2f}%")
            self.nivel_label_res.configure(text=f"{v.nivel} · {pct_nivel:.2f}%")
            self.efectivo_label_res.configure(text=f"{pct_efectivo:.4f}%")
            self.comision_label_res.configure(text=format_monto(comision_asesor))
            self.formula_label.configure(
                text=f"{comision_compania:.2f}% × {pct_nivel:.2f}% = {pct_efectivo:.4f}%"
            )

            diferenciales = calcular_diferenciales_cadena(
                asesor=v,
                superiores=self._cadena_preview(v),
                prima_total=prima,
                comision_compania=comision_compania,
            )
            if diferenciales:
                lineas = []
                total_diferencial = 0.0
                for item in diferenciales:
                    total_diferencial += item["monto"]
                    lineas.append(
                        f"{item['asesor_superior'].nombre_completo} · "
                        f"{item['nivel_asesor']} {item['porcentaje_nivel']:.2f}% − "
                        f"{item['nivel_inferior']} {item['porcentaje_inferior']:.2f}% "
                        f"= {item['porcentaje_diferencial']:.4f}% · "
                        f"{format_monto(item['monto'])}"
                    )
                lineas.append(
                    f"Total diferenciales: {format_monto(total_diferencial)}"
                )
                self.diferenciales_label.configure(text="\n".join(lineas))
            else:
                self.diferenciales_label.configure(
                    text="Sin superiores con diferencial"
                )

            fecha_preview = None
            if self.fecha_entry.get().strip():
                try:
                    fecha_preview = parse_fecha(self.fecha_entry.get())
                except Exception:
                    fecha_preview = None

            self._preview_data = self.service.preparar_datos_preview(
                vendedor=v,
                producto=p,
                prima_total=prima,
                porcentaje_efectivo=pct_efectivo,
                monto_comision=comision_asesor,
                diferenciales=diferenciales,
                moneda="USD" if self.moneda_usd_var.get() else "BS",
                prima_total_usd=usd,
                tasa_cambio=tasa,
                fecha_venta=fecha_preview,
                numero_poliza=self.poliza_entry.get().strip() or None,
                observaciones=self.obs_entry.get().strip() or None,
            )
        except InvalidDataError:
            self._reset_preview()
        except Exception:
            self._reset_preview()

    def _reset_preview(self):
        self._preview_data = None
        self.prima_label_res.configure(text=format_monto(None))
        self.prima_usd_label_res.configure(text="—")
        self.tasa_label_res.configure(text="—")
        self.compania_pct_label_res.configure(text="—")
        self.nivel_label_res.configure(text="—")
        self.efectivo_label_res.configure(text="0.0000%")
        self.comision_label_res.configure(text=format_monto(None))
        self.formula_label.configure(text="")
        self.diferenciales_label.configure(text="Sin superiores con diferencial")

    def _registrar(self):
        try:
            if not self._vendedores:
                raise InvalidDataError(
                    "No hay asesores registrados. Vaya a la sección Asesores."
                )
            if not self._productos:
                raise InvalidDataError(
                    "No hay productos financieros activos. Vaya a Productos Financieros."
                )
            v = self._vend_map.get(self.vendedor_combo.get())
            p = self._producto_map.get(self.producto_combo.get())
            if v is None or p is None:
                raise InvalidDataError("Seleccione asesor y producto financiero")

            moneda = "USD" if self.moneda_usd_var.get() else "BS"
            tasa = None
            if self.tasa_entry.get().strip():
                tasa = parse_monto(self.tasa_entry.get())
                if tasa <= 0:
                    raise InvalidDataError("La tasa del día debe ser mayor a 0")

            if moneda == "USD":
                if not self.prima_usd_entry.get().strip():
                    raise InvalidDataError("Ingrese la prima total en USD")
                prima_usd = parse_monto(self.prima_usd_entry.get())
                if prima_usd <= 0:
                    raise InvalidDataError("La prima total en USD debe ser mayor a 0")
                if tasa is None:
                    raise InvalidDataError(
                        "Ingrese la tasa del día para la prima en USD"
                    )
                prima = round(prima_usd * tasa, 2)
            else:
                prima = parse_monto(self.prima_entry.get())
                if prima <= 0:
                    raise InvalidDataError("La prima total debe ser mayor a 0")
                prima_usd = None

            fecha = (
                parse_fecha(self.fecha_entry.get())
                if self.fecha_entry.get().strip()
                else None
            )
            poliza = self.poliza_entry.get().strip() or None
            obs = self.obs_entry.get().strip() or None

            venta = self.service.registrar_venta_por_producto_financiero(
                vendedor_id=v.id,
                producto_financiero_id=p.id,
                prima_total=prima,
                moneda=moneda,
                prima_total_usd=prima_usd,
                tasa_cambio=tasa,
                fecha_venta=fecha,
                numero_poliza=poliza,
                observaciones=obs,
            )
            self._ultima_venta_id = venta.id
            messagebox.showinfo(
                "Comisión registrada",
                "La comisión se guardó con el nivel vigente del asesor.",
            )
            self._set_entry(self.prima_entry, "")
            self._set_entry(self.prima_usd_entry, "")
            self.poliza_entry.delete(0, "end")
            self.obs_entry.delete(0, "end")
            self.fecha_entry.delete(0, "end")
            self._calcular_preview()
            if self.on_venta_registrada:
                self.on_venta_registrada()
        except (InvalidDataError, ValueError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    # ------------------------------------------------------------------- pdf
    def _datos_para_pdf(self) -> dict:
        if self._preview_data:
            return self._preview_data
        if self._ultima_venta_id is not None:
            return self.service.obtener_datos_comision(self._ultima_venta_id)
        raise InvalidDataError(
            "Calcule una liquidación o registre una comisión antes de "
            "generar el PDF."
        )

    @staticmethod
    def _nombre_archivo(prefijo: str, data: dict) -> str:
        referencia = data.get("numero_poliza") or (
            f"Venta-{data.get('venta_id')}"
            if data.get("venta_id")
            else "vista-previa"
        )
        fecha = data.get("fecha")
        fecha_txt = (
            fecha.strftime("%Y%m%d")
            if hasattr(fecha, "strftime")
            else date.today().strftime("%Y%m%d")
        )
        limpio = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(referencia)).strip("_")
        return f"{prefijo}_{limpio or 'comision'}_{fecha_txt}.pdf"

    def _generar_pdf(self):
        try:
            data = self._datos_para_pdf()
            ruta = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar recibo de comisión",
                defaultextension=".pdf",
                initialfile=self._nombre_archivo("Recibo_Comision", data),
                filetypes=[("Documento PDF", "*.pdf")],
            )
            if not ruta:
                return
            destino = self.pdf_service.generar_recibo_comision_pdf(data, ruta)
            messagebox.showinfo(
                "PDF generado",
                f"El recibo se guardó correctamente en:\n{destino}",
            )
        except FinancialAppException as e:
            messagebox.showerror("Error al generar PDF", str(e))
        except Exception as e:
            messagebox.showerror("Error al generar PDF", str(e))

    def _exportar_reporte(self):
        try:
            desde_txt = simpledialog.askstring(
                "Reporte de comisiones",
                "Desde (DD/MM/AAAA). Deje vacío para no limitar:",
                parent=self,
            )
            if desde_txt is None:
                return
            hasta_txt = simpledialog.askstring(
                "Reporte de comisiones",
                "Hasta (DD/MM/AAAA). Deje vacío para no limitar:",
                parent=self,
            )
            if hasta_txt is None:
                return

            desde = parse_fecha(desde_txt) if desde_txt.strip() else None
            hasta = parse_fecha(hasta_txt) if hasta_txt.strip() else None
            if desde and hasta and desde > hasta:
                raise InvalidDataError(
                    "La fecha inicial no puede ser posterior a la fecha final."
                )

            asesor_id = None
            asesor_nombre = "Todos los asesores"
            v = self._vend_map.get(self.vendedor_combo.get())
            if v is not None:
                solo_asesor = messagebox.askyesno(
                    "Filtro por asesor",
                    f"¿Exportar solo las comisiones de {v.nombre_completo}?\n\n"
                    "No = incluir todas los asesores.",
                )
                if solo_asesor:
                    asesor_id = v.id
                    asesor_nombre = v.nombre_completo

            datos = self.service.listar_datos_comisiones(
                vendedor_id=asesor_id,
                fecha_inicio=desde,
                fecha_fin=hasta,
            )
            if not datos:
                raise InvalidDataError(
                    "No hay comisiones para exportar con ese filtro."
                )

            if desde or hasta:
                periodo = (
                    f"{desde.strftime('%d/%m/%Y') if desde else 'inicio'} "
                    f"a {hasta.strftime('%d/%m/%Y') if hasta else 'hoy'}"
                )
            else:
                periodo = "Todo el historial"

            filtro_info = {"periodo": periodo, "asesor": asesor_nombre}
            inicial = self._nombre_archivo(
                "Reporte_Comisiones",
                {"fecha": hasta or desde or date.today()},
            )
            ruta = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar reporte de comisiones",
                defaultextension=".pdf",
                initialfile=inicial,
                filetypes=[("Documento PDF", "*.pdf")],
            )
            if not ruta:
                return
            destino = self.pdf_service.generar_reporte_comisiones_pdf(
                datos, filtro_info, ruta
            )
            messagebox.showinfo(
                "Reporte generado",
                f"El reporte se guardó correctamente en:\n{destino}",
            )
        except FinancialAppException as e:
            messagebox.showerror("Error al generar reporte", str(e))
        except Exception as e:
            messagebox.showerror("Error al generar reporte", str(e))

    # ---------------------------------------------------------------- layout
    def apply_layout(self, compact: bool) -> None:
        if compact:
            self._stack(
                self.form_panel, self.receipt_panel, top_weight=1, bottom_weight=1
            )
        else:
            self._side_by_side(
                self.form_panel, self.receipt_panel, left_weight=3, right_weight=2
            )
