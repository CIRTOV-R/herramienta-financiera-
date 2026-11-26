#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Design tokens: "Libro de corretaje" — papel marfil, tinta, oxblood.

Depth strategy: borders-only (hairline rules) + tonal paper shifts. No shadows.
Spacing base: 4px. Type scale: 1.25 from 14px. Money in mono, always.
"""

from __future__ import annotations

import tkinter.font as tkfont
from typing import Optional

import customtkinter as ctk


class Color:
    # Surfaces — warm paper, whisper-quiet steps
    canvas = "#F3EEE4"
    panel = "#FBF8F2"
    panel_alt = "#F6F1E6"
    inset = "#EAE3D4"  # inputs are inset => darker than surroundings
    selection = "#EFE3DA"

    # Ink
    ink = "#241F1A"
    ink2 = "#5F564B"
    ink3 = "#93887A"

    # Structure
    rule = "#D9D0BF"
    rule_soft = "#E7DFD0"

    # One accent: oxblood stamp
    accent = "#8A3324"
    accent_hover = "#9C3D2C"
    accent_press = "#6F281C"
    accent_tint = "#F0E2D9"

    # Semantic (desaturated, ink-first)
    success = "#516B4A"
    success_tint = "#E6ECE1"
    warning = "#A1721F"
    danger = "#A23B2E"
    danger_tint = "#F3E0DB"

    # Level metals — the only place metal appears
    bronce = "#9A6B45"
    bronce_tint = "#F0E4D8"
    plata = "#7F7D77"
    plata_tint = "#E9E7E2"
    oro = "#B08A2E"
    oro_tint = "#F4EBD2"
    diamante = "#5E7F93"
    diamante_tint = "#E3EBF0"


class Space:
    xs = 4
    sm = 8
    md = 12
    lg = 16
    xl = 24
    xxl = 32


class Radius:
    control = 6
    panel = 10
    pill = 999


class Fonts:
    """Resolve families at runtime, once a Tk root exists."""

    ui_family: str = "DejaVu Sans"
    mono_family: str = "DejaVu Sans Mono"

    UI_STACK = (
        "Inter",
        "SF Pro Text",
        "Segoe UI Variable Text",
        "Segoe UI",
        "Cantarell",
        "Noto Sans",
        "DejaVu Sans",
    )
    MONO_STACK = (
        "JetBrains Mono",
        "SF Mono",
        "Cascadia Mono",
        "Consolas",
        "DejaVu Sans Mono",
        "Liberation Mono",
    )

    @classmethod
    def resolve(cls) -> None:
        try:
            available = set(tkfont.families())
        except Exception:
            return
        for name in cls.UI_STACK:
            if name in available:
                cls.ui_family = name
                break
        for name in cls.MONO_STACK:
            if name in available:
                cls.mono_family = name
                break

    @classmethod
    def ui(cls, size: int = 13, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=cls.ui_family, size=size, weight=weight)

    @classmethod
    def mono(cls, size: int = 13, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=cls.mono_family, size=size, weight=weight)


# ---------------------------------------------------------------- factories


def label(
    parent,
    text: str,
    *,
    size: int = 13,
    weight: str = "normal",
    color: str = Color.ink,
    mono: bool = False,
    **kwargs,
) -> ctk.CTkLabel:
    font = Fonts.mono(size, weight) if mono else Fonts.ui(size, weight)
    return ctk.CTkLabel(parent, text=text, font=font, text_color=color, **kwargs)


def caption(parent, text: str, **kwargs) -> ctk.CTkLabel:
    return label(parent, text, size=11, weight="bold", color=Color.ink3, **kwargs)


def entry(
    parent, *, placeholder: str = "", width: Optional[int] = None, **kwargs
) -> ctk.CTkEntry:
    return ctk.CTkEntry(
        parent,
        placeholder_text=placeholder,
        width=width or 140,
        height=34,
        corner_radius=Radius.control,
        border_width=1,
        fg_color=Color.inset,
        border_color=Color.rule,
        text_color=Color.ink,
        placeholder_text_color=Color.ink3,
        font=Fonts.ui(13),
        **kwargs,
    )


def combo(
    parent,
    values: list[str],
    *,
    width: Optional[int] = None,
    state: str = "readonly",
    command=None,
    **kwargs,
) -> ctk.CTkComboBox:
    return ctk.CTkComboBox(
        parent,
        values=values,
        width=width or 180,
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
        state=state,
        command=command,
        **kwargs,
    )


def button(
    parent,
    text: str,
    *,
    command=None,
    variant: str = "primary",
    width: Optional[int] = None,
    height: int = 36,
    **kwargs,
) -> ctk.CTkButton:
    if variant == "primary":
        colors = dict(
            fg_color=Color.accent,
            hover_color=Color.accent_hover,
            text_color="#FBF8F2",
            border_width=0,
        )
    elif variant == "ghost":
        colors = dict(
            fg_color="transparent",
            hover_color=Color.accent_tint,
            text_color=Color.ink2,
            border_width=1,
            border_color=Color.rule,
        )
    elif variant == "quiet":
        colors = dict(
            fg_color="transparent",
            hover_color=Color.panel_alt,
            text_color=Color.ink2,
            border_width=0,
        )
    elif variant == "danger":
        colors = dict(
            fg_color="transparent",
            hover_color=Color.danger_tint,
            text_color=Color.danger,
            border_width=1,
            border_color=Color.rule,
        )
    else:
        raise ValueError(f"Unknown button variant: {variant}")

    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width or 140,
        height=height,
        corner_radius=Radius.control,
        font=Fonts.ui(13, "bold"),
        **colors,
        **kwargs,
    )


def checkbox(parent, text: str, *, variable, **kwargs) -> ctk.CTkCheckBox:
    return ctk.CTkCheckBox(
        parent,
        text=text,
        variable=variable,
        corner_radius=4,
        border_width=2,
        fg_color=Color.accent,
        hover_color=Color.accent_hover,
        border_color=Color.rule,
        checkmark_color="#FBF8F2",
        text_color=Color.ink2,
        font=Fonts.ui(12),
        **kwargs,
    )


def radio(
    parent, text: str, *, variable, value, command=None, **kwargs
) -> ctk.CTkRadioButton:
    return ctk.CTkRadioButton(
        parent,
        text=text,
        variable=variable,
        value=value,
        command=command,
        fg_color=Color.accent,
        hover_color=Color.accent_hover,
        border_color=Color.rule,
        text_color=Color.ink2,
        font=Fonts.ui(12),
        radiobutton_width=16,
        radiobutton_height=16,
        **kwargs,
    )


def scrollbar(
    parent, *, orientation: str = "vertical", command=None, **kwargs
) -> ctk.CTkScrollbar:
    return ctk.CTkScrollbar(
        parent,
        orientation=orientation,
        command=command,
        button_color=Color.rule,
        button_hover_color=Color.ink3,
        fg_color=Color.panel,
        corner_radius=4,
        **kwargs,
    )
