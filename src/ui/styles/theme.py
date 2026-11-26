#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Global theme: "Libro de corretaje" (paper, ink, oxblood) + ttk ledger styles."""

from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

from ui.styles.tokens import Color, Fonts, Space


class AppTheme:
    """Application theme configuration."""

    PRIMARY = Color.accent
    SUCCESS = Color.success
    WARNING = Color.warning
    DANGER = Color.danger
    INFO = Color.diamante

    BG_LIGHT = Color.canvas
    BG_DARK = Color.ink
    CARD_LIGHT = Color.panel
    CARD_DARK = Color.panel_alt

    TEXT_LIGHT = Color.ink
    TEXT_DARK = Color.panel
    TEXT_MUTED_LIGHT = Color.ink2
    TEXT_MUTED_DARK = Color.ink3

    @staticmethod
    def configure() -> None:
        """Configure appearance, resolve fonts and register ttk styles."""
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        Fonts.resolve()
        AppTheme._configure_ttk()

    @staticmethod
    def _configure_ttk() -> None:
        ui = Fonts.ui_family
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Ledger.Treeview",
            background=Color.panel,
            fieldbackground=Color.panel,
            foreground=Color.ink,
            rowheight=32,
            borderwidth=0,
            relief="flat",
            font=(ui, 12),
        )
        style.map(
            "Ledger.Treeview",
            background=[("selected", Color.selection)],
            foreground=[("selected", Color.ink)],
        )
        style.configure(
            "Ledger.Treeview.Heading",
            background=Color.panel_alt,
            foreground=Color.ink2,
            relief="flat",
            borderwidth=0,
            padding=(Space.md, 7),
            font=(ui, 11, "bold"),
        )
        style.map(
            "Ledger.Treeview.Heading",
            background=[("active", Color.inset)],
            relief=[("pressed", "flat")],
        )
        try:
            style.layout(
                "Ledger.Treeview",
                [("Ledger.Treeview.treearea", {"sticky": "nswe"})],
            )
        except Exception:
            pass

        style.configure("TSeparator", background=Color.rule)
        style.configure(
            "TCombobox",
            fieldbackground=Color.inset,
            background=Color.inset,
            foreground=Color.ink,
            arrowcolor=Color.ink2,
            bordercolor=Color.rule,
            lightcolor=Color.rule,
            darkcolor=Color.rule,
            selectbackground=Color.selection,
            selectforeground=Color.ink,
            padding=6,
        )
