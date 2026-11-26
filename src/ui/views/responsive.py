#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional

import customtkinter as ctk

from ui.styles.tokens import Space


class ResponsiveView(ctk.CTkFrame):
    """Base frame that switches between wide (side-by-side) and compact
    (stacked) layouts based on the available width."""

    COMPACT_THRESHOLD = 880

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(parent, **kwargs)
        self._is_compact: Optional[bool] = None
        self.bind("<Configure>", self._handle_resize, add="+")

    def _handle_resize(self, event=None) -> None:
        # CustomTkinter dispatches configure events from internal widgets,
        # so use this view's own current width instead of the event's.
        width = self.winfo_width()
        if width <= 1:
            return
        compact = width < self.COMPACT_THRESHOLD
        if compact != self._is_compact:
            self._is_compact = compact
            self.apply_layout(compact)

    def apply_layout(self, compact: bool) -> None:
        """Re-grid the view's panels. Override in subclasses."""
        raise NotImplementedError

    def _stack(
        self, top, bottom, top_row: int = 0, top_weight: int = 1, bottom_weight: int = 1
    ) -> None:
        """Stack two panels vertically (compact mode)."""
        self.grid_rowconfigure(top_row, weight=top_weight)
        self.grid_rowconfigure(top_row + 1, weight=bottom_weight)
        top.grid(
            row=top_row,
            column=0,
            columnspan=2,
            rowspan=1,
            padx=0,
            pady=(0, Space.md),
            sticky="nsew",
        )
        bottom.grid(
            row=top_row + 1,
            column=0,
            columnspan=2,
            rowspan=1,
            padx=0,
            pady=0,
            sticky="nsew",
        )

    def _side_by_side(
        self, left, right, left_weight: int = 1, right_weight: int = 2
    ) -> None:
        """Place two panels side by side (wide mode)."""
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)
        self.grid_columnconfigure(0, weight=left_weight, uniform="panels")
        self.grid_columnconfigure(1, weight=right_weight, uniform="panels")
        left.grid(
            row=0,
            column=0,
            columnspan=1,
            rowspan=1,
            padx=(0, Space.md),
            pady=0,
            sticky="nsew",
        )
        right.grid(
            row=0,
            column=1,
            columnspan=1,
            rowspan=1,
            padx=0,
            pady=0,
            sticky="nsew",
        )
