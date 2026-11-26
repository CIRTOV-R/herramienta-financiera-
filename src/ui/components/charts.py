#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Small canvas charts for the Reports section.

They are dependency-free on purpose: the application stays local-first and the
charts inherit the same paper/ink/oxblood language as the rest of the UI.
"""

from __future__ import annotations

import math
import tkinter as tk
from typing import Optional, Sequence

import customtkinter as ctk

from ui.styles.tokens import Color, Fonts, Radius, Space, label


CHART_PALETTE = [
    "#8A3324",  # oxblood
    "#B08A2E",  # gold
    "#5E7F93",  # diamond
    "#9A6B45",  # bronze
    "#7F7D77",  # silver
    "#516B4A",  # success
    "#A1721F",  # warning
    "#A23B2E",  # danger
    "#6E5A4B",
    "#B56576",
    "#7A8B99",
    "#C08A3E",
]


def fmt_compact(value: float) -> str:
    """Format chart-axis numbers without noise."""
    if value is None:
        return "—"
    abs_value = abs(value)
    if abs_value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M".replace(".0M", "M")
    if abs_value >= 1_000:
        return f"{value / 1_000:.1f}k".replace(".0k", "k")
    if abs_value >= 100:
        return f"{value:.0f}"
    if abs_value >= 1:
        return f"{value:.1f}".rstrip("0").rstrip(".")
    if abs_value == 0:
        return "0"
    return f"{value:.2f}"


def _nice_ticks(min_value: float, max_value: float, target: int = 4) -> list[float]:
    if max_value == min_value:
        max_value = min_value + 1
    span = max_value - min_value
    raw_step = span / max(1, target)
    power = 10 ** math.floor(math.log10(abs(raw_step))) if raw_step else 1
    fraction = raw_step / power if power else 1
    if fraction <= 1:
        nice_fraction = 1
    elif fraction <= 2:
        nice_fraction = 2
    elif fraction <= 5:
        nice_fraction = 5
    else:
        nice_fraction = 10
    step = nice_fraction * power
    start = math.floor(min_value / step) * step
    ticks = []
    value = start
    limit = max_value + step * 0.001
    while value <= limit and len(ticks) < 12:
        ticks.append(round(value, 8))
        value += step
    if ticks and ticks[-1] < max_value:
        ticks.append(round(ticks[-1] + step, 8))
    return ticks


class ChartCard(ctk.CTkFrame):
    """A paper card with a title, optional legend and a resizable canvas."""

    def __init__(
        self,
        parent,
        title: str,
        subtitle: Optional[str] = None,
        *,
        height: int = 238,
        chart_height: Optional[int] = None,
        **kwargs,
    ):
        super().__init__(
            parent,
            fg_color=Color.panel,
            corner_radius=Radius.panel,
            border_width=1,
            border_color=Color.rule,
            **kwargs,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._head = ctk.CTkFrame(self, fg_color="transparent")
        self._head.grid(
            row=0, column=0, sticky="ew", padx=Space.lg, pady=(Space.md, 0)
        )
        self._head.grid_columnconfigure(0, weight=1)

        label(self._head, title, size=13, weight="bold").grid(
            row=0, column=0, sticky="w"
        )
        if subtitle:
            label(self._head, subtitle, size=10, color=Color.ink3).grid(
                row=1, column=0, sticky="w", pady=(1, 0)
            )

        self._legend = ctk.CTkFrame(self._head, fg_color="transparent")
        self._legend.grid(row=0, column=1, rowspan=2, sticky="e")

        self.canvas = tk.Canvas(
            self,
            bg=Color.panel,
            highlightthickness=0,
            bd=0,
            height=chart_height or height,
            relief="flat",
        )
        self.canvas.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=Space.sm,
            pady=(Space.sm, Space.md),
        )
        self.canvas.bind("<Configure>", self._on_resize, add="+")

        self._empty_text = "Sin datos en el período"
        self._resize_job = None

    # ------------------------------------------------------------------ utils
    def _on_resize(self, _event=None) -> None:
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.after(30, self._redraw)

    def set_legend(self, items: Sequence[tuple[str, str]]) -> None:
        for child in self._legend.winfo_children():
            child.destroy()
        for index, (text, color) in enumerate(items):
            chip = ctk.CTkFrame(self._legend, fg_color="transparent")
            chip.grid(row=0, column=index, padx=(Space.sm, 0))
            label(chip, "●", size=9, color=color).pack(side="left")
            label(chip, text, size=10, color=Color.ink3).pack(
                side="left", padx=(3, 0)
            )

    def _draw_empty(self) -> None:
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width <= 4 or height <= 4:
            return
        cx, cy = width / 2, height / 2
        self.canvas.create_oval(
            cx - 18,
            cy - 42,
            cx + 18,
            cy - 6,
            outline=Color.rule,
            width=1,
        )
        self.canvas.create_line(
            cx - 8, cy - 24, cx + 8, cy - 24, fill=Color.rule, width=2
        )
        self.canvas.create_text(
            cx,
            cy + 16,
            text=self._empty_text,
            fill=Color.ink3,
            font=(Fonts.ui_family, 10),
        )

    def _redraw(self) -> None:
        raise NotImplementedError


class BarChart(ChartCard):
    """Grouped or single series bar chart with a zero baseline."""

    def __init__(self, parent, title, subtitle=None, *, height=238, **kwargs):
        super().__init__(parent, title, subtitle, height=height, **kwargs)
        self._labels: list[str] = []
        self._series: list[dict] = []
        self._formatter = fmt_compact

    def set_data(
        self,
        labels: Sequence[str],
        series: Sequence[dict],
        *,
        formatter=None,
    ) -> None:
        self._labels = list(labels)
        self._series = [
            {
                "name": item.get("name", ""),
                "color": item.get("color", Color.accent),
                "values": list(item.get("values", [])),
            }
            for item in series
        ]
        if formatter is not None:
            self._formatter = formatter
        legend = [
            (item["name"], item["color"])
            for item in self._series
            if item.get("name")
        ]
        if len(self._series) > 1 and legend:
            self.set_legend(legend)
        else:
            self.set_legend([])
        self._redraw()

    def _redraw(self) -> None:
        self.canvas.delete("all")
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width <= 4 or height <= 4:
            return

        labels = self._labels
        series = [item for item in self._series if item["values"]]
        all_values = [value for item in series for value in item["values"]]
        if not labels or not series or not all_values:
            self._draw_empty()
            return
        if all(abs(value) < 0.000001 for value in all_values):
            self._draw_empty()
            return

        left = 58
        right = 14
        top = 18
        bottom = 36
        plot_w = max(10, width - left - right)
        plot_h = max(10, height - top - bottom)

        min_value = min(0.0, min(all_values))
        max_value = max(0.0, max(all_values))
        if max_value == min_value:
            max_value = min_value + 1
        if max_value > 0:
            max_value *= 1.10
        if min_value < 0:
            min_value *= 1.12

        ticks = _nice_ticks(min_value, max_value, 4)
        actual_min = min(min_value, ticks[0] if ticks else min_value)
        actual_max = max(max_value, ticks[-1] if ticks else max_value)
        if actual_max == actual_min:
            actual_max = actual_min + 1

        def y_of(value: float) -> float:
            return top + (actual_max - value) / (
                actual_max - actual_min
            ) * plot_h

        # Horizontal rules + value labels
        for tick in ticks:
            y = y_of(tick)
            self.canvas.create_line(
                left,
                y,
                left + plot_w,
                y,
                fill=Color.rule_soft if tick != 0 else Color.rule,
                width=1,
            )
            self.canvas.create_text(
                left - 8,
                y,
                text=self._formatter(tick),
                anchor="e",
                fill=Color.ink3,
                font=(Fonts.ui_family, 9),
            )

        group_count = len(labels)
        slot = plot_w / max(1, group_count)
        series_count = len(series)
        group_width = slot * (0.68 if series_count > 1 else 0.58)
        bar_gap = 2.0
        bar_width = max(
            2.0,
            (group_width - bar_gap * (series_count - 1)) / series_count,
        )
        zero_y = y_of(0)

        max_value_label = 12 if group_count <= 18 else 0
        for index, label_text in enumerate(labels):
            group_left = left + slot * index + (slot - group_width) / 2
            for series_index, item in enumerate(series):
                if index >= len(item["values"]):
                    continue
                value = item["values"][index]
                if abs(value) < 0.000001:
                    continue
                x0 = group_left + series_index * (bar_width + bar_gap)
                x1 = x0 + bar_width
                y_value = y_of(value)
                y0 = min(y_value, zero_y)
                y1 = max(y_value, zero_y)
                self.canvas.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=item["color"],
                    outline="",
                )
                if (
                    max_value_label
                    and series_count == 1
                    and group_count <= max_value_label
                ):
                    self.canvas.create_text(
                        (x0 + x1) / 2,
                        y_value - 6 if value >= 0 else y_value + 6,
                        text=self._formatter(value),
                        anchor="s" if value >= 0 else "n",
                        fill=Color.ink2,
                        font=(Fonts.mono_family, 8),
                    )

        # X labels, skipped automatically when they would collide
        max_labels = max(2, int(plot_w / 48))
        step = max(1, math.ceil(group_count / max_labels))
        for index in range(0, group_count, step):
            center = left + slot * index + slot / 2
            self.canvas.create_text(
                center,
                height - bottom + 14,
                text=labels[index],
                fill=Color.ink3,
                font=(Fonts.ui_family, 9),
            )
        if (group_count - 1) % step != 0 and group_count > 1:
            center = left + slot * (group_count - 1) + slot / 2
            self.canvas.create_text(
                center,
                height - bottom + 14,
                text=labels[-1],
                fill=Color.ink3,
                font=(Fonts.ui_family, 9),
            )


class DonutChart(ChartCard):
    """Donut chart with an inline legend, ideal for product mix."""

    def __init__(self, parent, title, subtitle=None, *, height=238, **kwargs):
        super().__init__(parent, title, subtitle, height=height, **kwargs)
        self._items: list[dict] = []
        self._center_label = "Total"
        self._formatter = fmt_compact

    def set_data(
        self,
        items: Sequence[dict],
        *,
        center_label: str = "Total",
        formatter=None,
    ) -> None:
        self._items = [
            {
                "label": item.get("label", ""),
                "value": float(item.get("value", 0) or 0),
                "color": item.get(
                    "color",
                    CHART_PALETTE[index % len(CHART_PALETTE)],
                ),
            }
            for index, item in enumerate(items)
        ]
        self._center_label = center_label
        if formatter is not None:
            self._formatter = formatter
        self.set_legend([])
        self._redraw()

    def _draw_legend(
        self,
        items: list[dict],
        x: float,
        y_start: float,
        max_width: float,
        total: float,
    ) -> None:
        available = self.canvas.winfo_height() - y_start - 12
        row_height = min(26, max(18, available / max(1, len(items))))
        visible = max(1, int(available // row_height))
        for index, item in enumerate(items[:visible]):
            y = y_start + index * row_height
            self.canvas.create_rectangle(
                x,
                y + 2,
                x + 8,
                y + 10,
                fill=item["color"],
                outline="",
            )
            text = item["label"]
            if len(text) > 30:
                text = text[:29] + "…"
            self.canvas.create_text(
                x + 14,
                y + 6,
                text=text,
                anchor="w",
                fill=Color.ink,
                font=(Fonts.ui_family, 9),
            )
            share = (item["value"] / total * 100) if total else 0
            value_text = f"{self._formatter(item['value'])} · {share:.0f}%"
            self.canvas.create_text(
                x + max_width,
                y + 6,
                text=value_text,
                anchor="e",
                fill=Color.ink2,
                font=(Fonts.mono_family, 9),
            )
        if len(items) > visible:
            y = y_start + visible * row_height
            self.canvas.create_text(
                x,
                y + 4,
                text=f"+{len(items) - visible} más",
                anchor="w",
                fill=Color.ink3,
                font=(Fonts.ui_family, 8),
            )

    def _redraw(self) -> None:
        self.canvas.delete("all")
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width <= 4 or height <= 4:
            return

        items = [item for item in self._items if item["value"] > 0]
        if not items:
            self._draw_empty()
            return

        items.sort(key=lambda item: item["value"], reverse=True)
        if len(items) > 7:
            rest = sum(item["value"] for item in items[6:])
            items = items[:6] + [
                {"label": "Otros", "value": rest, "color": Color.ink3}
            ]
        total = sum(item["value"] for item in items)
        if total <= 0:
            self._draw_empty()
            return

        side_legend = width >= 390
        if side_legend:
            diameter = min(height - 22, width * 0.48)
        else:
            diameter = min(height * 0.58, width * 0.62)
        cx = 14 + diameter / 2 if side_legend else width / 2
        cy = height / 2 if side_legend else 12 + diameter / 2
        box = (
            cx - diameter / 2,
            cy - diameter / 2,
            cx + diameter / 2,
            cy + diameter / 2,
        )

        angle = 90.0
        for item in items:
            extent = -item["value"] / total * 360
            self.canvas.create_arc(
                *box,
                start=angle,
                extent=extent,
                fill=item["color"],
                outline=Color.panel,
                width=2,
                style=tk.PIESLICE,
            )
            angle += extent

        inner = diameter * 0.56
        self.canvas.create_oval(
            cx - inner / 2,
            cy - inner / 2,
            cx + inner / 2,
            cy + inner / 2,
            fill=Color.panel,
            outline="",
        )
        self.canvas.create_text(
            cx,
            cy - 6,
            text=self._formatter(total),
            fill=Color.ink,
            font=(Fonts.mono_family, 15, "bold"),
        )
        self.canvas.create_text(
            cx,
            cy + 12,
            text=self._center_label,
            fill=Color.ink3,
            font=(Fonts.ui_family, 8),
        )

        if side_legend:
            legend_x = cx + diameter / 2 + 18
            legend_width = width - legend_x - 14
            self._draw_legend(
                items, legend_x, 14, legend_width, total
            )
        else:
            legend_y = cy + diameter / 2 + 8
            self._draw_legend(
                items, 14, legend_y, width - 36, total
            )
