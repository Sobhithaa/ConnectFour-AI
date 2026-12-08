"""Small canvas-drawn widgets with rounded corners (Tk has none built in)."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable

from connect_four.gui.theme import (
    ACCENT,
    ACCENT_HOVER,
    FONT_BUTTON,
    FONT_STATUS,
    PANEL,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TRACK,
)


def rounded_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    """Polygon points for a rounded rectangle; draw with `smooth=True`."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    return [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]


class RoundedButton(tk.Canvas):
    """A clickable rounded button that changes colour on hover."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        *,
        width: int = 150,
        height: int = 40,
        radius: int = 12,
        bg: str = ACCENT,
        hover_bg: str = ACCENT_HOVER,
        fg: str = TEXT_PRIMARY,
        font: tuple = FONT_BUTTON,
    ) -> None:
        super().__init__(
            parent, width=width, height=height, bg=parent["bg"],
            highlightthickness=0, bd=0, cursor="hand2",
        )
        self.command = command
        self.bg_color = bg
        self.hover_color = hover_bg
        self.fg = fg
        self.radius = radius
        self.w = width
        self.h = height
        self.text = text
        self.font = font
        self._render(self.bg_color)
        self.bind("<Enter>", lambda _e: self._render(self.hover_color))
        self.bind("<Leave>", lambda _e: self._render(self.bg_color))
        self.bind("<Button-1>", lambda _e: self.command())

    def _render(self, fill: str) -> None:
        self.delete("all")
        points = rounded_rect_points(1, 1, self.w - 1, self.h - 1, self.radius)
        self.create_polygon(points, smooth=True, fill=fill, outline="")
        self.create_text(self.w / 2, self.h / 2, text=self.text, fill=self.fg, font=self.font)


class SegmentedControl(tk.Canvas):
    """A row of mutually exclusive options; calls `on_change` with the new one."""

    def __init__(
        self,
        parent: tk.Widget,
        options: list[str],
        initial: str,
        on_change: Callable[[str], None],
        *,
        width: int = 260,
        height: int = 38,
        radius: int = 12,
    ) -> None:
        super().__init__(
            parent, width=width, height=height, bg=parent["bg"],
            highlightthickness=0, bd=0, cursor="hand2",
        )
        self.options = options
        self.selected = initial
        self.on_change = on_change
        self.w = width
        self.h = height
        self.radius = radius
        self.segment_width = width / len(options)
        self._render()
        self.bind("<Button-1>", self._on_click)

    def _render(self) -> None:
        self.delete("all")
        track = rounded_rect_points(0, 0, self.w, self.h, self.radius)
        self.create_polygon(track, smooth=True, fill=TRACK, outline="")

        index = self.options.index(self.selected)
        x1 = index * self.segment_width + 3
        x2 = x1 + self.segment_width - 6
        active = rounded_rect_points(x1, 3, x2, self.h - 3, max(self.radius - 4, 6))
        self.create_polygon(active, smooth=True, fill=ACCENT, outline="")

        for i, option in enumerate(self.options):
            cx = i * self.segment_width + self.segment_width / 2
            fg = TEXT_PRIMARY if option == self.selected else TEXT_SECONDARY
            self.create_text(cx, self.h / 2, text=option, fill=fg, font=FONT_BUTTON)

    def _on_click(self, event: tk.Event) -> None:
        index = max(0, min(len(self.options) - 1, int(event.x // self.segment_width)))
        option = self.options[index]
        if option != self.selected:
            self.selected = option
            self._render()
            self.on_change(option)


class StatusPill(tk.Canvas):
    """A pill-shaped label with a coloured dot, used for turn/result status."""

    def __init__(self, parent: tk.Widget, *, width: int = 300, height: int = 34) -> None:
        super().__init__(
            parent, width=width, height=height, bg=parent["bg"],
            highlightthickness=0, bd=0,
        )
        self.w = width
        self.h = height
        self.set("", TEXT_SECONDARY)

    def set(self, text: str, color: str) -> None:
        self.delete("all")
        points = rounded_rect_points(0, 0, self.w, self.h, self.h / 2)
        self.create_polygon(points, smooth=True, fill=PANEL, outline="")
        self.create_oval(16, self.h / 2 - 5, 26, self.h / 2 + 5, fill=color, outline="")
        self.create_text(
            self.w / 2 + 8, self.h / 2, text=text, fill=TEXT_PRIMARY, font=FONT_STATUS,
        )
