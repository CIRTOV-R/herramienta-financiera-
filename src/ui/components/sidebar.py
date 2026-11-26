#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grouped navigation rail — the spine of the ledger book."""

from __future__ import annotations

from typing import Callable, Optional, Sequence

import customtkinter as ctk

from ui.styles.tokens import Color, Fonts, Radius, Space, label


class Sidebar(ctk.CTkFrame):
    """Fixed-width rail with grouped sections and a local-data footer."""

    WIDTH = 240

    def __init__(
        self,
        parent,
        sections: Sequence[dict],
        on_select: Callable[[str], None],
        db_ok: bool = False,
    ):
        super().__init__(
            parent,
            width=self.WIDTH,
            fg_color=Color.canvas,
            corner_radius=0,
            border_width=0,
        )
        self.grid_propagate(False)
        self._on_select = on_select
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active: Optional[str] = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_brand()
        self._build_nav(sections)
        self._build_footer(db_ok)

    # ------------------------------------------------------------------ brand
    def _build_brand(self) -> None:
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.grid(
            row=0, column=0, sticky="ew", padx=Space.lg, pady=(Space.xl, Space.xl)
        )
        brand.grid_columnconfigure(1, weight=1)

        mark = ctk.CTkFrame(
            brand,
            width=32,
            height=32,
            fg_color=Color.accent,
            corner_radius=Radius.control,
        )
        mark.grid(row=0, column=0, rowspan=2, sticky="nw")
        mark.grid_propagate(False)
        label(mark, "HF", size=11, weight="bold", mono=True, color=Color.panel).place(
            relx=0.5, rely=0.5, anchor="center"
        )

        label(brand, "Herramienta Financiera", size=13, weight="bold").grid(
            row=0, column=1, sticky="sw", padx=(Space.md, 0)
        )
        label(brand, "Libro de corretaje", size=10, color=Color.ink3).grid(
            row=1, column=1, sticky="nw", padx=(Space.md, 0)
        )

        ctk.CTkFrame(self, fg_color=Color.rule, height=1, corner_radius=0).grid(
            row=0, column=0, sticky="sew"
        )

    # -------------------------------------------------------------------- nav
    def _build_nav(self, sections: Sequence[dict]) -> None:
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.grid(row=1, column=0, sticky="new", padx=Space.md, pady=(Space.lg, 0))
        nav.grid_columnconfigure(0, weight=1)

        row = 0
        current_group = None
        for section in sections:
            group = section.get("group", "")
            if group != current_group:
                if current_group is not None:
                    row += 1
                label(
                    nav,
                    group.upper(),
                    size=9,
                    weight="bold",
                    color=Color.ink3,
                ).grid(
                    row=row,
                    column=0,
                    sticky="w",
                    padx=Space.sm,
                    pady=(Space.sm if current_group is not None else 0, Space.xs),
                )
                row += 1
                current_group = group

            btn = ctk.CTkButton(
                nav,
                text=section["label"],
                anchor="w",
                height=34,
                corner_radius=Radius.control,
                fg_color="transparent",
                hover_color=Color.panel_alt,
                text_color=Color.ink2,
                font=Fonts.ui(13),
                command=lambda key=section["key"]: self._on_select(key),
            )
            btn.grid(row=row, column=0, sticky="ew", pady=1)
            self._buttons[section["key"]] = btn
            row += 1

    # ----------------------------------------------------------------- footer
    def _build_footer(self, db_ok: bool) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="sew", padx=Space.lg, pady=(0, Space.lg))
        footer.grid_columnconfigure(1, weight=1)

        ctk.CTkFrame(footer, fg_color=Color.rule_soft, height=1, corner_radius=0).grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, Space.md)
        )

        self._dot = label(footer, "●", size=9, color=Color.ink3)
        self._dot.grid(row=1, column=0, sticky="w")
        self._status = label(footer, "Base de datos", size=11, color=Color.ink2)
        self._status.grid(row=1, column=1, sticky="w", padx=(Space.xs, 0))
        label(footer, "Datos 100% locales", size=10, color=Color.ink3).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(2, 0)
        )
        self.set_db_status(db_ok)

    # ------------------------------------------------------------------- api
    def set_active(self, key: str) -> None:
        self._active = key
        for item_key, btn in self._buttons.items():
            active = item_key == key
            btn.configure(
                fg_color=Color.accent_tint if active else "transparent",
                text_color=Color.ink if active else Color.ink2,
                font=Fonts.ui(13, "bold" if active else "normal"),
                hover_color=Color.accent_tint if active else Color.panel_alt,
            )

    def set_db_status(self, ok: bool) -> None:
        if ok:
            self._dot.configure(text_color=Color.success)
            self._status.configure(
                text="Base de datos · en línea", text_color=Color.ink2
            )
        else:
            self._dot.configure(text_color=Color.danger)
            self._status.configure(
                text="Base de datos · sin conexión", text_color=Color.danger
            )
