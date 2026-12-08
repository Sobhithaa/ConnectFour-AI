"""Side panel explaining the computer's last search: work done and pruning saved."""

from __future__ import annotations

import tkinter as tk

from connect_four.gui.theme import (
    ALPHA_BETA_COLOR,
    DIVIDER,
    FONT_BODY,
    FONT_HEADING,
    FONT_LABEL,
    FONT_NUMBER,
    FONT_SMALL,
    MINIMAX_COLOR,
    PANEL,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TRACK,
)
from connect_four.gui.widgets import rounded_rect_points
from connect_four.report import format_score, savings
from connect_four.search import ALGORITHMS, ALPHA_BETA, MINIMAX, SearchResult, SearchStats

ALGORITHM_COLORS = {MINIMAX: MINIMAX_COLOR, ALPHA_BETA: ALPHA_BETA_COLOR}

PAD = 20
ROW_HEIGHT = 24

SCORE_HELP = (
    "Under the board: the computer's score for each column (higher is better). "
    "\"at most\" marks an upper bound: alpha-beta stopped as soon as it proved "
    "that column cannot beat the best one."
)


class AnalysisPanel(tk.Canvas):
    def __init__(self, parent: tk.Widget, *, width: int, height: int) -> None:
        super().__init__(
            parent, width=width, height=height, bg=parent["bg"], highlightthickness=0, bd=0,
        )
        self.w = width
        self.h = height
        self.show_intro()

    # --- Public views ------------------------------------------------------

    def show_intro(self) -> None:
        y = self._begin()
        self._text(PAD, y, "Waiting for the computer's first move", FONT_HEADING)
        self._wrapped(
            PAD, y + 30,
            "Each time the computer moves, this panel shows how much of the game "
            "tree its search examined.\n\n"
            "Minimax looks at every possible sequence of moves up to the chosen "
            "depth. Alpha-beta pruning skips branches that provably cannot change "
            "the decision, so it reaches the same move while visiting far fewer "
            "positions.\n\n"
            "Turn on Compare to run both algorithms on every move and see the "
            "difference.",
            TEXT_SECONDARY,
        )

    def show_progress(self, depth: int, progress: dict[str, SearchStats], running: str) -> None:
        y = self._begin()
        self._text(PAD, y, f"Searching {depth} moves ahead...", FONT_HEADING)
        y += 40
        for algorithm, stats in progress.items():
            if algorithm == running:
                state = "running"
            elif stats.seconds:
                state = "done"
            else:
                state = "waiting"
            self._text(PAD, y, algorithm, FONT_NUMBER, ALGORITHM_COLORS[algorithm])
            self._text(self.w - PAD, y, state, FONT_SMALL, TEXT_SECONDARY, anchor="e")
            self._text(PAD, y + 24, f"{stats.nodes:,} nodes visited", FONT_BODY)
            y += 62

    def show_results(self, results: dict[str, SearchResult], played: str) -> None:
        result = results[played]
        y = self._begin()
        self._text(PAD, y, f"{played} · depth {result.depth}", FONT_HEADING,
                   ALGORITHM_COLORS[played])
        self._text(
            PAD, y + 24,
            f"Played column {result.column}  (score {format_score(result.score)})",
            FONT_BODY, TEXT_SECONDARY,
        )
        y = self._divider(y + 50)

        stats = result.stats
        rows = [
            ("Nodes visited", f"{stats.nodes:,}"),
            ("Leaves evaluated", f"{stats.leaves:,}"),
            ("Cut-offs", f"{stats.cutoffs:,}"),
            ("Moves pruned", f"{stats.pruned:,}"),
            ("Search time", f"{stats.seconds * 1000:,.0f} ms"),
        ]
        for name, value in rows:
            self._text(PAD, y, name, FONT_BODY, TEXT_SECONDARY)
            self._text(self.w - PAD, y, value, FONT_NUMBER, anchor="e")
            y += ROW_HEIGHT
        y = self._divider(y + 4)

        self._text(PAD, y, "MINIMAX VS ALPHA-BETA", FONT_LABEL, TEXT_MUTED)
        y += 24
        if len(results) == len(ALGORITHMS):
            y = self._comparison(y, results[MINIMAX], results[ALPHA_BETA])
        else:
            y = self._wrapped(
                PAD, y,
                "Turn on Compare to also run the other algorithm on this move "
                "and see how many positions pruning saves.",
                TEXT_SECONDARY,
            )
        y = self._divider(y + 8)
        self._wrapped(PAD, y, SCORE_HELP, TEXT_MUTED, FONT_SMALL)

    # --- Pieces ------------------------------------------------------------

    def _comparison(self, y: int, mm: SearchResult, ab: SearchResult) -> int:
        """Node-count bars for both algorithms plus a one-line verdict."""
        most = max(mm.stats.nodes, ab.stats.nodes)
        bar_x1, bar_x2 = PAD + 84, self.w - PAD - 64
        for result in (mm, ab):
            color = ALGORITHM_COLORS[result.algorithm]
            self._text(PAD, y, result.algorithm, FONT_SMALL, TEXT_SECONDARY)
            self.create_rectangle(bar_x1, y - 6, bar_x2, y + 6, fill=TRACK, outline="")
            fill_to = bar_x1 + max(3, (bar_x2 - bar_x1) * result.stats.nodes / most)
            self.create_rectangle(bar_x1, y - 6, fill_to, y + 6, fill=color, outline="")
            self._text(self.w - PAD, y, f"{result.stats.nodes:,}", FONT_NUMBER, anchor="e")
            y += ROW_HEIGHT

        if mm.column == ab.column and mm.score == ab.score:
            verdict = (
                f"Alpha-beta skipped {savings(mm.stats.nodes, ab.stats.nodes):.1%} of the "
                f"nodes and found the same move (column {ab.column}, score "
                f"{format_score(ab.score)})."
            )
            if ab.stats.seconds:
                verdict += f" {mm.stats.seconds / ab.stats.seconds:,.0f}× faster."
        else:
            verdict = "The algorithms disagreed -- this should never happen!"
        return self._wrapped(PAD, y + 4, verdict, TEXT_PRIMARY)

    def _begin(self) -> int:
        """Clear the panel, draw its card and title; return the y to continue at."""
        self.delete("all")
        card = rounded_rect_points(0, 0, self.w, self.h, 18)
        self.create_polygon(card, smooth=True, fill=PANEL, outline="")
        self._text(PAD, PAD + 4, "SEARCH ANALYSIS", FONT_LABEL, TEXT_MUTED)
        return PAD + 32

    def _divider(self, y: int) -> int:
        self.create_line(PAD, y, self.w - PAD, y, fill=DIVIDER)
        return y + 20

    def _text(
        self, x: float, y: float, text: str, font: tuple,
        color: str = TEXT_PRIMARY, anchor: str = "w",
    ) -> None:
        self.create_text(x, y, text=text, fill=color, font=font, anchor=anchor)

    def _wrapped(
        self, x: float, y: float, text: str, color: str, font: tuple = FONT_BODY,
    ) -> int:
        """Draw word-wrapped text from its top-left; return the y below it."""
        item = self.create_text(
            x, y, text=text, fill=color, font=font, anchor="nw", width=self.w - 2 * PAD,
        )
        return self.bbox(item)[3]
