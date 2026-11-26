#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from tkinter import messagebox

import customtkinter as ctk

from core.exceptions import (
    DatabaseConnectionError,
    DatabaseOperationError,
    InvalidDataError,
)
from models.vendedor import NIVELES_ASESOR
from services.vendedor_service import VendedorService
from ui.components.ui import (
    Col,
    LevelChip,
    Panel,
    button,
    field,
    label,
    panel_title,
    table,
)
from ui.styles.tokens import Color, Space
from ui.views.responsive import ResponsiveView


class VendedoresView(ResponsiveView):
    """Advisor registry with level management and change history."""

    SUPERIOR_ROOT = "Sin superior / raíz"

    def __init__(self, parent, on_changed=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.service = VendedorService()
        self.on_changed = on_changed
        self.vendedores_cache = []
        self.historial_cache = []
        self.asesor_map: dict[str, object] = {}

        self._build_left()
        self._build_right()
        self.refresh()

    # ------------------------------------------------------------------- left
    def _build_left(self) -> None:
        self.left_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=Color.rule,
            scrollbar_button_hover_color=Color.ink3,
        )
        self.left_frame.grid_columnconfigure(0, weight=1)
        self.left_frame.grid_rowconfigure(2, weight=1)

        self.form_panel = Panel(self.left_frame)
        body = self.form_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(
            body,
            "Nuevo asesor",
            "El nivel se fija al registrar; luego puede cambiarse.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md))

        self.nombre_entry = field(body, 1, "Nombre")
        self.apellido_entry = field(body, 2, "Apellido")
        self.email_entry = field(body, 3, "Email", placeholder="Opcional")
        self.telefono_entry = field(body, 4, "Teléfono", placeholder="Opcional")
        self.nivel_registro_var = ctk.StringVar(value="Bronce")
        self.nivel_registro_combo = field(
            body,
            5,
            "Nivel inicial",
            kind="combo",
            values=list(NIVELES_ASESOR.keys()),
            variable=self.nivel_registro_var,
        )
        self.superior_registro_var = ctk.StringVar(value="Sin superior / raíz")
        self.superior_registro_combo = field(
            body,
            6,
            "Asesor superior",
            kind="combo",
            values=["Sin superior / raíz"],
            variable=self.superior_registro_var,
        )
        self.guardar_btn = button(
            body, "Guardar asesor", command=self._guardar, height=36
        )
        self.guardar_btn.grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

        self.level_panel = Panel(self.left_frame)
        body = self.level_panel.body
        body.grid_columnconfigure(1, weight=1)
        panel_title(body, "Gestión de niveles").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md)
        )

        self.asesor_var = ctk.StringVar(value="")
        self.asesor_combo = field(
            body,
            1,
            "Asesor",
            kind="combo",
            values=[],
            variable=self.asesor_var,
            command=self._on_asesor_select,
        )

        current = ctk.CTkFrame(body, fg_color="transparent")
        current.grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(Space.xs, Space.md)
        )
        label(current, "Nivel actual", size=11, color=Color.ink3).pack(
            side="left", padx=(0, Space.sm)
        )
        self.nivel_chip = LevelChip(current, "—")
        self.nivel_chip.pack(side="left")

        self.nuevo_nivel_var = ctk.StringVar(value="Bronce")
        field(
            body,
            3,
            "Nuevo nivel",
            kind="combo",
            values=list(NIVELES_ASESOR.keys()),
            variable=self.nuevo_nivel_var,
        )
        self.motivo_entry = field(body, 4, "Motivo", placeholder="Opcional")
        self.cambiar_nivel_btn = button(
            body,
            "Guardar cambio de nivel",
            variant="ghost",
            command=self._cambiar_nivel,
            height=36,
        )
        self.cambiar_nivel_btn.grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

        self.superior_edit_var = ctk.StringVar(value="Sin superior / raíz")
        self.superior_edit_combo = field(
            body,
            6,
            "Superior / patrocinador",
            kind="combo",
            values=["Sin superior / raíz"],
            variable=self.superior_edit_var,
        )
        self.cambiar_superior_btn = button(
            body,
            "Actualizar superior",
            variant="ghost",
            command=self._cambiar_superior,
            height=36,
        )
        self.cambiar_superior_btn.grid(
            row=7, column=0, columnspan=2, sticky="ew", pady=(Space.md, 0)
        )

        self.red_panel = Panel(self.left_frame)
        body = self.red_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        panel_title(
            body,
            "Red de reclutamiento",
            "Quién reclutó a quién, desde la raíz.",
        ).grid(row=0, column=0, sticky="ew", pady=(0, Space.sm))
        red_cols = [
            Col("superior", "Superior", 170, "w", stretch=True),
            Col("nivel", "Nivel", 80, "w"),
            Col("porcentaje", "%", 60, "e"),
            Col("activo", "Activo", 60, "center"),
        ]
        wrap, self.red_tree = table(body, red_cols, height=8)
        wrap.grid(row=1, column=0, sticky="nsew")
        self.red_tree.configure(show="tree headings")
        self.red_tree.heading("#0", text="Asesor")
        self.red_tree.column("#0", width=200, minwidth=120, stretch=True)
        self.red_tree.bind("<<TreeviewSelect>>", self._on_red_select)

        self.form_panel.grid(row=0, column=0, sticky="new", pady=(0, Space.md))
        self.level_panel.grid(row=1, column=0, sticky="new", pady=(0, Space.md))
        self.red_panel.grid(row=2, column=0, sticky="nsew")

    # ------------------------------------------------------------------ right
    def _build_right(self) -> None:
        self.right_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(0, weight=3)
        self.right_frame.grid_rowconfigure(1, weight=2)

        self.table_panel = Panel(self.right_frame)
        body = self.table_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)
        panel_title(body, "Asesores registrados", meta="").grid(
            row=0, column=0, sticky="ew", pady=(0, Space.md)
        )
        self.summary_label = label(body, "", size=11, color=Color.ink3)
        self.summary_label.grid(row=1, column=0, sticky="w", pady=(0, Space.sm))

        columns = [
            Col("id", "ID", 44, "e"),
            Col("nombre", "Nombre", 190, "w", stretch=True),
            Col("nivel", "Nivel", 106, "w"),
            Col("porcentaje", "% nivel", 70, "e"),
            Col("email", "Email", 180, "w"),
            Col("telefono", "Teléfono", 110, "w"),
            Col("activo", "Activo", 64, "center"),
        ]
        wrap, self.tree = table(body, columns, height=9)
        wrap.grid(row=2, column=0, sticky="nsew")

        self.hist_panel = Panel(self.right_frame)
        body = self.hist_panel.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)
        panel_title(
            body, "Historial de cambios", "Quién subió, cuándo y por qué."
        ).grid(row=0, column=0, sticky="ew", pady=(0, Space.sm))

        self.hist_filter_var = ctk.StringVar(value="Todos los asesores")
        self.hist_filter_combo = ctk.CTkComboBox(
            body,
            values=["Todos los asesores"],
            variable=self.hist_filter_var,
            height=32,
            corner_radius=6,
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
            command=self._cargar_historial,
        )
        self.hist_filter_combo.grid(row=1, column=0, sticky="w", pady=(0, Space.sm))

        hist_cols = [
            Col("fecha_hora", "Fecha y hora", 140),
            Col("asesor", "Asesor", 160, stretch=True),
            Col("anterior", "Anterior", 110),
            Col("nuevo", "Nuevo", 110),
            Col("motivo", "Motivo", 180),
        ]
        wrap, self.hist_tree = table(body, hist_cols, height=7)
        wrap.grid(row=2, column=0, sticky="nsew")

        self.table_panel.grid(row=0, column=0, sticky="nsew", pady=(0, Space.md))
        self.hist_panel.grid(row=1, column=0, sticky="nsew")

    # ------------------------------------------------------------------- data
    def _build_asesor_map(self):
        self.vendedores_cache = self.service.listar_vendedores()
        values = []
        self.asesor_map = {}
        self._asesor_text_by_id = {}
        for v in self.vendedores_cache:
            text = f"{v.nombre_completo} · {v.nivel} {float(v.porcentaje_nivel):.0f}%"
            values.append(text)
            self.asesor_map[text] = v
            self._asesor_text_by_id[v.id] = text
        superior_values = [self.SUPERIOR_ROOT]
        self.superior_map = {self.SUPERIOR_ROOT: None}
        self._superior_text_by_id = {}
        for v in self.vendedores_cache:
            text = f"{v.nombre_completo} · {v.nivel} (#{v.id})"
            superior_values.append(text)
            self.superior_map[text] = v
            self._superior_text_by_id[v.id] = text
        self.superior_registro_combo.configure(values=superior_values)
        self.superior_edit_combo.configure(values=superior_values)
        if self.superior_registro_var.get() not in superior_values:
            self.superior_registro_var.set(self.SUPERIOR_ROOT)
        if self.superior_edit_var.get() not in superior_values:
            self.superior_edit_var.set(self.SUPERIOR_ROOT)

        self.asesor_combo.configure(values=values if values else [""])
        if values:
            if self.asesor_var.get() not in values:
                self.asesor_var.set(values[0])
            self._on_asesor_select(self.asesor_var.get())
        else:
            self.asesor_var.set("")
            self.nivel_chip.set("—")

        hist_values = ["Todos los asesores"] + values
        self.hist_filter_combo.configure(values=hist_values)
        if self.hist_filter_var.get() not in hist_values:
            self.hist_filter_var.set("Todos los asesores")
        self._cargar_historial()

    def _on_asesor_select(self, choice):
        v = self.asesor_map.get(choice)
        if v is None:
            self.nivel_chip.set("—")
            return
        self.nivel_chip.set(v.nivel, float(v.porcentaje_nivel))
        if v.nivel in NIVELES_ASESOR:
            self.nuevo_nivel_var.set(v.nivel)
        self.superior_edit_var.set(
            self._superior_text_by_id.get(
                v.asesor_superior_id, self.SUPERIOR_ROOT
            )
        )

    def _cargar_arbol(self):
        self.red_tree.delete(*self.red_tree.get_children())
        by_id = {v.id: v for v in self.vendedores_cache}
        children: dict[int, list] = {}
        roots = []
        for v in self.vendedores_cache:
            parent_id = v.asesor_superior_id
            if parent_id is not None and parent_id in by_id and parent_id != v.id:
                children.setdefault(parent_id, []).append(v)
            else:
                roots.append(v)

        def sort_key(item):
            return (item.apellido, item.nombre)

        visited = set()

        def insertar(v, parent=""):
            if v.id in visited:
                return
            visited.add(v.id)
            superior = by_id.get(v.asesor_superior_id)
            self.red_tree.insert(
                parent,
                "end",
                iid=str(v.id),
                text=f"{v.nombre_completo} · {v.nivel}",
                values=(
                    superior.nombre_completo if superior else "—",
                    v.nivel,
                    f"{float(v.porcentaje_nivel):.2f}%",
                    "Sí" if v.activo else "No",
                ),
            )
            for child in sorted(children.get(v.id, []), key=sort_key):
                insertar(child, str(v.id))

        for root in sorted(roots, key=sort_key):
            insertar(root)
        for v in sorted(self.vendedores_cache, key=sort_key):
            if v.id not in visited:
                insertar(v)

    def _on_red_select(self, event=None):
        selection = self.red_tree.selection()
        if not selection:
            return
        v = next(
            (x for x in self.vendedores_cache if str(x.id) == selection[0]), None
        )
        if v is None:
            return
        text = self._asesor_text_by_id.get(v.id)
        if text:
            self.asesor_var.set(text)
            self._on_asesor_select(text)

    def refresh(self):
        try:
            self.tree.delete(*self.tree.get_children())
            self.vendedores_cache = self.service.listar_vendedores()
            for v in self.vendedores_cache:
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        v.id,
                        v.nombre_completo,
                        v.nivel,
                        f"{float(v.porcentaje_nivel):.2f}%",
                        v.email or "",
                        v.telefono or "",
                        "Sí" if v.activo else "No",
                    ),
                )
            activos = [v for v in self.vendedores_cache if v.activo]
            por_nivel = {}
            for v in activos:
                por_nivel[v.nivel] = por_nivel.get(v.nivel, 0) + 1
            detalle = " · ".join(
                f"{nivel} {por_nivel[nivel]}"
                for nivel in NIVELES_ASESOR
                if nivel in por_nivel
            )
            self.summary_label.configure(
                text=f"{len(activos)} activos" + (f" · {detalle}" if detalle else "")
            )
            self._build_asesor_map()
            self._cargar_arbol()
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    def _cargar_historial(self, choice=None):
        try:
            self.hist_tree.delete(*self.hist_tree.get_children())
            filtro = self.hist_filter_var.get()
            asesor_id = None
            if filtro and filtro != "Todos los asesores":
                v = self.asesor_map.get(filtro)
                if v is not None:
                    asesor_id = v.id
            hist = self.service.obtener_historial(asesor_id)
            for h in hist:
                asesor_nombre = "-"
                v = next(
                    (x for x in self.vendedores_cache if x.id == h.asesor_id), None
                )
                if v is not None:
                    asesor_nombre = v.nombre_completo
                fh = h.fecha_hora
                if fh is not None:
                    try:
                        fh_str = fh.strftime("%Y-%m-%d %H:%M")
                    except Exception:
                        fh_str = str(fh)
                else:
                    fh_str = "-"
                self.hist_tree.insert(
                    "",
                    "end",
                    values=(
                        fh_str,
                        asesor_nombre,
                        f"{h.nivel_anterior} {float(h.porcentaje_anterior):.0f}%",
                        f"{h.nivel_nuevo} {float(h.porcentaje_nuevo):.0f}%",
                        h.motivo or "",
                    ),
                )
        except (DatabaseConnectionError, DatabaseOperationError):
            pass

    # ---------------------------------------------------------------- actions
    def _guardar(self):
        try:
            superior = self.superior_map.get(self.superior_registro_var.get())
            self.service.registrar_vendedor(
                nombre=self.nombre_entry.get(),
                apellido=self.apellido_entry.get(),
                email=self.email_entry.get().strip() or None,
                telefono=self.telefono_entry.get().strip() or None,
                nivel=self.nivel_registro_var.get(),
                asesor_superior_id=superior.id if superior else None,
            )
            messagebox.showinfo(
                "Asesor registrado",
                "El asesor quedó registrado con su nivel y patrocinador.",
            )
            for entry in (
                self.nombre_entry,
                self.apellido_entry,
                self.email_entry,
                self.telefono_entry,
            ):
                entry.delete(0, "end")
            self.superior_registro_var.set(self.SUPERIOR_ROOT)
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _cambiar_superior(self):
        try:
            v = self.asesor_map.get(self.asesor_var.get())
            if v is None:
                raise InvalidDataError("Seleccione un asesor")
            superior = self.superior_map.get(self.superior_edit_var.get())
            self.service.cambiar_superior(
                asesor_id=v.id,
                nuevo_superior_id=superior.id if superior else None,
            )
            messagebox.showinfo(
                "Red actualizada", "El superior del asesor quedó actualizado."
            )
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    def _cambiar_nivel(self):
        try:
            v = self.asesor_map.get(self.asesor_var.get())
            if v is None:
                raise InvalidDataError("Seleccione un asesor")
            self.service.cambiar_nivel(
                asesor_id=v.id,
                nuevo_nivel=self.nuevo_nivel_var.get(),
                motivo=self.motivo_entry.get(),
            )
            messagebox.showinfo("Nivel actualizado", "El cambio quedó en el historial.")
            self.motivo_entry.delete(0, "end")
            self.refresh()
            if self.on_changed:
                self.on_changed()
        except (InvalidDataError, DatabaseOperationError) as e:
            messagebox.showerror("Error", str(e))

    # ---------------------------------------------------------------- layout
    def apply_layout(self, compact: bool) -> None:
        if compact:
            self._stack(
                self.left_frame, self.right_frame, top_weight=1, bottom_weight=1
            )
        else:
            self._side_by_side(
                self.left_frame, self.right_frame, left_weight=2, right_weight=3
            )
