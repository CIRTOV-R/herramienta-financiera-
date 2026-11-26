#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared UI building blocks for the "Libro de corretaje" design language.

Depth is expressed with hairline rules and tonal paper shifts, never shadows.
"""

from __future__ import annotations

from dataclasses import dataclass
from tkinter import ttk
from typing import Literal, Optional, Sequence

import customtkinter as ctk

from ui.styles.tokens import (
    Color,
    Fonts,
    Radius,
    Space,
    button,
    checkbox,
    combo,
    entry,
    label,
    radio,
    scrollbar,
)

__all__ = [
    "Panel",
    "LevelChip",
    "Col",
    "field",
    "table",
    "panel_title",
    "rule",
    "level_reference",
    "button",
    "checkbox",
    "combo",
    "entry",
    "label",
    "radio",
    "scrollbar",
]


LEVEL_STYLES = {
    "Bronce": (Color.bronce, Color.bronce_tint),
    "Plata": (Color.plata, Color.plata_tint),
    "Oro": (Color.oro, Color.oro_tint),
    "Diamante": (Color.diamante, Color.diamante_tint),
}


class Panel(ctk.CTkFrame):
    """A paper panel: warm surface, hairline border, generous inner padding.

    ``scroll=True`` makes the body scroll internally, which keeps compact
    layouts usable when the available height is smaller than the form.
    """

    def __init__(
        self,
        parent,
        *,
        pad: int = Space.lg,
        fg_color: str = Color.panel,
        scroll: bool = False,
        **kwargs,
    ):
        super().__init__(
            parent,
            fg_color=fg_color,
            corner_radius=Radius.panel,
            border_width=1,
            border_color=Color.rule,
            **kwargs,
        )
        if scroll:
            self.body = ctk.CTkScrollableFrame(
                self,
                fg_color="transparent",
                corner_radius=0,
                scrollbar_button_color=Color.rule,
                scrollbar_button_hover_color=Color.ink3,
            )
        else:
            self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=pad, pady=pad)


def rule(parent, *, color: str = Color.rule, pady: int = Space.md) -> ctk.CTkFrame:
    line = ctk.CTkFrame(parent, fg_color=color, height=1, corner_radius=0)
    line.grid_propagate(False)
    return line


def panel_title(
    parent, title: str, caption: Optional[str] = None, *, meta: Optional[str] = None
):
    """A panel heading row. Caller grids the returned frame."""
    head = ctk.CTkFrame(parent, fg_color="transparent")
    head.grid_columnconfigure(0, weight=1)
    label(head, title, size=15, weight="bold").grid(row=0, column=0, sticky="w")
    if caption:
        label(head, caption, size=11, color=Color.ink3).grid(
            row=1, column=0, sticky="w", pady=(2, 0)
        )
    if meta:
        label(head, meta, size=11, color=Color.ink3).grid(
            row=0, column=1, rowspan=2, sticky="e"
        )
    return head


def field(
    parent,
    row: int,
    text: str,
    *,
    kind: str = "entry",
    placeholder: str = "",
    values: Optional[Sequence[str]] = None,
    width: Optional[int] = None,
    mono: bool = False,
    command=None,
    variable=None,
    column: int = 0,
):
    """Label + input pair. Parent must give weight to column+1."""
    label(parent, text, size=12, color=Color.ink2).grid(
        row=row, column=column, sticky="w", pady=(0, Space.xs)
    )

    if kind == "combo":
        widget = ctk.CTkComboBox(
            parent,
            values=list(values or []),
            width=width or 200,
            height=34,
            corner_radius=Radius.control,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            button_color=Color.panel_alt,
            button_hover_color=Color.accent_tint,
            dropdown_fg_color=Color.panel,
            dropdown_hover_color=Color.accent_tint,
            dropdown_text_color=Color.ink,
            text_color=Color.ink,
            font=Fonts.ui(13),
            dropdown_font=Fonts.ui(13),
            state="readonly",
            command=command,
            variable=variable,
        )
    else:
        widget = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            width=width or 200,
            height=34,
            corner_radius=Radius.control,
            border_width=1,
            fg_color=Color.inset,
            border_color=Color.rule,
            text_color=Color.ink,
            placeholder_text_color=Color.ink3,
            font=Fonts.mono(13) if mono else Fonts.ui(13),
        )

    widget.grid(
        row=row, column=column + 1, sticky="ew", padx=(Space.md, 0), pady=(0, Space.xs)
    )
    return widget


def hint(parent, row: int, text: str, *, columnspan: int = 2):
    label(parent, text, size=10, color=Color.ink3).grid(
        row=row, column=0, columnspan=columnspan, sticky="w", pady=(0, Space.sm)
    )


@dataclass(frozen=True)
class Col:
    key: str
    title: str
    width: int = 120
    anchor: Literal["nw", "n", "ne", "w", "center", "e", "sw", "s", "se"] = "w"
    stretch: bool = False


def table(
    parent,
    columns: Sequence[Col],
    *,
    height: int = 12,
    style: str = "Ledger.Treeview",
):
    """Hairline ledger table with its own scrollbars. Returns (wrapper, tree)."""
    wrap = ctk.CTkFrame(parent, fg_color="transparent")
    wrap.grid_columnconfigure(0, weight=1)
    wrap.grid_rowconfigure(0, weight=1)

    keys = [c.key for c in columns]
    tree = ttk.Treeview(wrap, columns=keys, show="headings", style=style, height=height)
    for c in columns:
        tree.heading(c.key, text=c.title, anchor=c.anchor)
        tree.column(
            c.key,
            width=c.width,
            anchor=c.anchor,
            stretch=c.stretch,
            minwidth=max(40, c.width // 2),
        )

    yscroll = scrollbar(wrap, command=tree.yview)
    xscroll = scrollbar(wrap, orientation="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    tree.grid(row=0, column=0, sticky="nsew")
    yscroll.grid(row=0, column=1, sticky="ns", padx=(Space.sm, 0))
    xscroll.grid(row=1, column=0, sticky="ew", pady=(Space.sm, 0))
    return wrap, tree


class LevelChip(ctk.CTkFrame):
    """Metal medallion for an advisor level. Only metal in the interface."""

    def __init__(self, parent, nivel: str = "—", porcentaje: Optional[float] = None):
        self._metal, self._tint = LEVEL_STYLES.get(nivel, (Color.ink3, Color.panel_alt))
        super().__init__(
            parent,
            fg_color=self._tint,
            corner_radius=Radius.pill,
            border_width=1,
            border_color=self._metal,
        )
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(padx=Space.sm + 2, pady=2)
        self._dot = label(row, "●", size=9, color=self._metal)
        self._dot.pack(side="left", padx=(0, Space.xs))
        self._text = label(row, "", size=11, weight="bold", color=Color.ink)
        self._text.pack(side="left")
        self.set(nivel, porcentaje)

    def set(self, nivel: str, porcentaje: Optional[float] = None) -> None:
        self._metal, self._tint = LEVEL_STYLES.get(nivel, (Color.ink3, Color.panel_alt))
        self.configure(fg_color=self._tint, border_color=self._metal)
        self._dot.configure(text_color=self._metal)
        text = nivel if nivel and nivel != "—" else "Sin nivel"
        if porcentaje is not None and nivel and nivel != "—":
            text = f"{nivel} · {porcentaje:.0f}%"
        self._text.configure(text=text)


def level_reference(parent) -> ctk.CTkFrame:
    """The four metal levels as a quiet reference strip."""
    strip = ctk.CTkFrame(parent, fg_color="transparent")
    for i, (nivel, pct) in enumerate(
        (("Bronce", 70), ("Plata", 75), ("Oro", 78), ("Diamante", 80))
    ):
        LevelChip(strip, nivel, pct).grid(row=0, column=i, padx=(0, Space.sm))
    return strip
