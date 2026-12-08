"""Main Connect Four window: board drawing, input handling and turn flow."""

from __future__ import annotations

import threading
import tkinter as tk
from collections.abc import Callable

from connect_four.board import (
    COLS,
    COMPUTER,
    EMPTY,
    HUMAN,
    ROWS,
    copy_board,
    create_board,
    drop_piece,
    has_won,
    is_column_open,
    is_full,
)
from connect_four.gui.analysis import AnalysisPanel
from connect_four.gui.theme import (
    ACCENT,
    BG,
    BOARD,
    BOARD_HEIGHT,
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    CELL_SIZE,
    COMPUTER_HIGHLIGHT,
    COMPUTER_MAIN,
    COMPUTER_RIM,
    FONT_BODY,
    FONT_BUTTON,
    FONT_LABEL,
    FONT_OVERLAY_SUBTITLE,
    FONT_OVERLAY_TITLE,
    FONT_SCORE,
    FONT_TITLE,
    HOLE_EMPTY,
    HOLE_RIM,
    HUMAN_HIGHLIGHT,
    HUMAN_MAIN,
    HUMAN_RIM,
    MARGIN,
    PANEL,
    PANEL_HOVER,
    PIECE_RADIUS,
    PREVIEW_HEIGHT,
    SCORE_STRIP_HEIGHT,
    SHADOW,
    SIDEBAR_WIDTH,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from connect_four.gui.widgets import (
    RoundedButton,
    SegmentedControl,
    StatusPill,
    rounded_rect_points,
)
from connect_four.report import format_score
from connect_four.search import (
    ALGORITHMS,
    ALPHA_BETA,
    SearchResult,
    SearchStats,
    choose_move,
)

# (fill, rim, highlight) colours for each cell value
PIECE_COLORS = {
    EMPTY: (HOLE_EMPTY, HOLE_RIM, None),
    HUMAN: (HUMAN_MAIN, HUMAN_RIM, HUMAN_HIGHLIGHT),
    COMPUTER: (COMPUTER_MAIN, COMPUTER_RIM, COMPUTER_HIGHLIGHT),
}

YOU_START = "You"
COMPUTER_STARTS = "Computer"
COMPARE_OFF = "Off"
COMPARE_ON = "Run both"
DEPTHS = [str(depth) for depth in range(1, 8)]
DEFAULT_DEPTH = 5
COMPUTER_DELAY_MS = 250  # pause before the computer moves, so it feels natural
POLL_MS = 40  # how often to check on a running search
PREVIEW_Y = MARGIN + PREVIEW_HEIGHT / 2  # where the hover piece sits
SCORE_Y = BOARD_HEIGHT + SCORE_STRIP_HEIGHT / 2  # where column scores are written


def column_center_x(col: int) -> float:
    return MARGIN + col * CELL_SIZE + CELL_SIZE / 2


def row_center_y(board_row: int) -> float:
    # Board row 0 is the bottom, but the canvas draws top-down.
    display_row = ROWS - 1 - board_row
    return MARGIN + PREVIEW_HEIGHT + display_row * CELL_SIZE + CELL_SIZE / 2


class ConnectFourApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Connect Four -- Minimax & Alpha-Beta")
        self.resizable(False, False)
        self.configure(bg=BG)

        # Game state
        self.board = create_board()
        self.game_over = False
        self.human_turn = True
        self.human_starts = True

        # Search settings (take effect on the computer's next move)
        self.algorithm = ALPHA_BETA
        self.depth = DEFAULT_DEPTH
        self.compare = False

        # The computer's most recent search, shown under the board
        self.last_result: SearchResult | None = None
        # Bumped on every new game so a search still running from an old game
        # is ignored when it finishes.
        self.search_id = 0

        # UI state
        self.animating = False
        self.hover_col: int | None = None
        self.overlay: tuple[str, str] | None = None  # (title, subtitle) when shown
        self.overlay_button_bbox: tuple[float, float, float, float] | None = None

        self._build_widgets()
        self._new_game()

    # --- Layout ------------------------------------------------------------

    def _build_widgets(self) -> None:
        outer = tk.Frame(self, bg=BG)
        outer.pack(padx=28, pady=24)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header, text="Connect Four", fg=TEXT_PRIMARY, bg=BG, font=FONT_TITLE,
        ).pack(anchor="w")
        tk.Label(
            header, text="You vs. a computer that plans ahead with minimax search",
            fg=TEXT_SECONDARY, bg=BG, font=FONT_BODY,
        ).pack(anchor="w")

        body = tk.Frame(outer, bg=BG)
        body.pack()

        game = tk.Frame(body, bg=BG)
        game.pack(side="left", anchor="n")
        self.status_pill = StatusPill(game, width=CANVAS_WIDTH, height=34)
        self.status_pill.pack(pady=(0, 10))
        self.canvas = tk.Canvas(
            game, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg=BG,
            highlightthickness=0, bd=0,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda _e: self._set_hover(None))

        sidebar = tk.Frame(body, bg=BG)
        sidebar.pack(side="left", anchor="n", padx=(24, 0))
        control_width = SIDEBAR_WIDTH

        self._setting(sidebar, "ALGORITHM")
        SegmentedControl(
            sidebar, list(ALGORITHMS), self.algorithm, self._on_algorithm_change,
            width=control_width, height=32,
        ).pack(anchor="w")

        self._setting(sidebar, "SEARCH DEPTH  (moves looked ahead)")
        SegmentedControl(
            sidebar, DEPTHS, str(self.depth), self._on_depth_change,
            width=control_width, height=32,
        ).pack(anchor="w")

        self._setting(sidebar, "COMPARE  (also run the other algorithm)")
        SegmentedControl(
            sidebar, [COMPARE_OFF, COMPARE_ON], COMPARE_OFF, self._on_compare_change,
            width=control_width, height=32,
        ).pack(anchor="w")

        self._setting(sidebar, "FIRST MOVE")
        game_row = tk.Frame(sidebar, bg=BG)
        game_row.pack(anchor="w")
        SegmentedControl(
            game_row, [YOU_START, COMPUTER_STARTS], YOU_START, self._on_starter_change,
            width=control_width - 120, height=32,
        ).pack(side="left", padx=(0, 10))
        RoundedButton(
            game_row, "New Game", self._new_game, width=110, height=32,
            bg=PANEL, hover_bg=PANEL_HOVER,
        ).pack(side="left")

        self.analysis = AnalysisPanel(sidebar, width=SIDEBAR_WIDTH, height=470)
        self.analysis.pack(anchor="w", pady=(18, 0))

    def _setting(self, parent: tk.Widget, label: str) -> None:
        tk.Label(
            parent, text=label, fg=TEXT_SECONDARY, bg=BG, font=FONT_LABEL,
        ).pack(anchor="w", pady=(10, 4))

    # --- Control callbacks -------------------------------------------------

    def _on_algorithm_change(self, value: str) -> None:
        self.algorithm = value

    def _on_depth_change(self, value: str) -> None:
        self.depth = int(value)

    def _on_compare_change(self, value: str) -> None:
        self.compare = value == COMPARE_ON

    def _on_starter_change(self, value: str) -> None:
        self.human_starts = value == YOU_START
        self._new_game()

    # --- Game flow ---------------------------------------------------------

    def _new_game(self) -> None:
        self.board = create_board()
        self.game_over = False
        self.animating = False
        self.human_turn = self.human_starts
        self.hover_col = None
        self.overlay = None
        self.overlay_button_bbox = None
        self.last_result = None
        self.search_id += 1
        self.analysis.show_intro()
        self._draw()
        if self.human_turn:
            self.status_pill.set("Your turn", HUMAN_MAIN)
        else:
            self._schedule_computer_move()

    def _can_human_move(self) -> bool:
        return self.human_turn and not self.game_over and not self.animating

    def _on_click(self, event: tk.Event) -> None:
        if self.overlay:
            if self.overlay_button_bbox and _point_in_bbox(event.x, event.y, self.overlay_button_bbox):
                self._new_game()
            return

        if not self._can_human_move():
            return
        col = self._col_from_x(event.x)
        if col is None or not is_column_open(self.board, col):
            return

        row = drop_piece(self.board, col, HUMAN)
        self.last_result = None  # its column scores describe the old position
        self._set_hover(None)
        self.human_turn = False
        self._animate_drop(col, row, HUMAN, self._after_human_drop)

    def _after_human_drop(self) -> None:
        if has_won(self.board, HUMAN):
            self._end_game("You win!", "Nice one -- play again?", HUMAN_MAIN)
        elif is_full(self.board):
            self._end_game("It's a draw", "The board is full.", TEXT_SECONDARY)
        else:
            self._schedule_computer_move()

    def _schedule_computer_move(self) -> None:
        self.status_pill.set("Computer is thinking...", COMPUTER_MAIN)
        search_id = self.search_id
        self.after(COMPUTER_DELAY_MS, lambda: self._start_search(search_id))

    def _start_search(self, search_id: int) -> None:
        """Run the search on a worker thread so the window stays responsive.

        Plain minimax at depth 6-7 takes seconds; meanwhile the analysis panel
        shows the node counters climbing.
        """
        if search_id != self.search_id or self.game_over:
            return

        board = copy_board(self.board)
        depth = self.depth
        played = self.algorithm
        others = [a for a in ALGORITHMS if a != played] if self.compare else []
        algorithms = [played, *others]  # the one that picks the move runs first

        progress = {a: SearchStats() for a in algorithms}
        results: dict[str, SearchResult] = {}

        def work() -> None:
            for algorithm in algorithms:
                results[algorithm] = choose_move(board, depth, algorithm, stats=progress[algorithm])

        worker = threading.Thread(target=work, daemon=True)
        worker.start()

        def poll() -> None:
            if search_id != self.search_id:
                return  # a new game started; drop this search
            if worker.is_alive():
                running = next((a for a in algorithms if a not in results), played)
                self.analysis.show_progress(depth, progress, running)
                self.after(POLL_MS, poll)
            else:
                self._computer_move(results, played)

        poll()

    def _computer_move(self, results: dict[str, SearchResult], played: str) -> None:
        if self.game_over:
            return
        self.last_result = results[played]
        self.analysis.show_results(results, played)
        col = self.last_result.column
        row = drop_piece(self.board, col, COMPUTER)
        self._animate_drop(col, row, COMPUTER, self._after_computer_drop)

    def _after_computer_drop(self) -> None:
        if has_won(self.board, COMPUTER):
            self._end_game("Computer wins", "Better luck next time!", COMPUTER_MAIN)
        elif is_full(self.board):
            self._end_game("It's a draw", "The board is full.", TEXT_SECONDARY)
        else:
            self.human_turn = True
            self.status_pill.set("Your turn", HUMAN_MAIN)

    def _end_game(self, title: str, subtitle: str, color: str) -> None:
        self.game_over = True
        self.status_pill.set(title, color)
        self.overlay = (title, subtitle)
        self._draw()

    # --- Hover -------------------------------------------------------------

    def _col_from_x(self, x: int) -> int | None:
        col = (x - MARGIN) // CELL_SIZE
        return int(col) if 0 <= col < COLS else None

    def _on_motion(self, event: tk.Event) -> None:
        self._set_hover(self._col_from_x(event.x) if self._can_human_move() else None)

    def _set_hover(self, col: int | None) -> None:
        if col != self.hover_col:
            self.hover_col = col
            self._draw()

    # --- Animation ---------------------------------------------------------

    def _animate_drop(self, col: int, row: int, piece: int, on_complete: Callable[[], None]) -> None:
        """Slide a piece from the preview strip down into (row, col)."""
        self.animating = True
        start_y = PREVIEW_Y
        end_y = row_center_y(row)
        steps = 12

        def step(i: int) -> None:
            if i > steps:
                self.animating = False
                self._draw()
                on_complete()
                return
            t = i / steps
            eased = 1 - (1 - t) ** 3  # ease-out cubic: fast start, gentle landing
            y = start_y + (end_y - start_y) * eased
            self._draw(falling=(col, row, y, piece))
            self.after(14, lambda: step(i + 1))

        step(0)

    # --- Drawing -----------------------------------------------------------

    def _draw(self, falling: tuple[int, int, float, int] | None = None) -> None:
        """Redraw the whole canvas.

        `falling` is (col, row, y, piece) for a piece mid-animation; its target
        cell is drawn empty until it lands.
        """
        self.canvas.delete("all")

        shadow = rounded_rect_points(6, 8, CANVAS_WIDTH - 2, BOARD_HEIGHT - 2, 26)
        self.canvas.create_polygon(shadow, smooth=True, fill=SHADOW, outline="")
        panel = rounded_rect_points(2, 2, CANVAS_WIDTH - 6, BOARD_HEIGHT - 6, 26)
        self.canvas.create_polygon(panel, smooth=True, fill=BOARD, outline="")

        if self.hover_col is not None and self._can_human_move():
            cx, r = column_center_x(self.hover_col), PIECE_RADIUS
            self.canvas.create_oval(
                cx - r, PREVIEW_Y - r, cx + r, PREVIEW_Y + r, outline=HUMAN_MAIN, width=3,
            )

        for row in range(ROWS):
            for col in range(COLS):
                piece = self.board[row][col]
                if falling and (col, row) == falling[:2]:
                    piece = EMPTY
                self._draw_piece(column_center_x(col), row_center_y(row), *PIECE_COLORS[piece])

        if falling:
            col, _, y, piece = falling
            self._draw_piece(column_center_x(col), y, *PIECE_COLORS[piece])

        self._draw_column_scores()

        if self.overlay:
            self._draw_overlay(*self.overlay)

    def _draw_column_scores(self) -> None:
        """Write the computer's score for each column under the board."""
        result = self.last_result
        if result is None:
            return
        for col, score in result.column_scores.items():
            cx = column_center_x(col)
            if col == result.column:
                pill = rounded_rect_points(cx - 32, SCORE_Y - 14, cx + 32, SCORE_Y + 14, 14)
                self.canvas.create_polygon(pill, smooth=True, fill=ACCENT, outline="")
                color = TEXT_PRIMARY
            elif col in result.bounds:
                color = TEXT_MUTED
            else:
                color = TEXT_SECONDARY

            if col in result.bounds:
                # Alpha-beta only proved an upper bound for this column.
                self.canvas.create_text(
                    cx, SCORE_Y - 10, text="at most", fill=TEXT_MUTED, font=FONT_LABEL,
                )
                self.canvas.create_text(cx, SCORE_Y + 7, text=format_score(score), fill=color,
                                        font=FONT_SCORE)
            else:
                self.canvas.create_text(cx, SCORE_Y, text=format_score(score), fill=color,
                                        font=FONT_SCORE)

    def _draw_piece(self, cx: float, cy: float, fill: str, rim: str, highlight: str | None) -> None:
        r = PIECE_RADIUS
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, outline=rim, width=2)
        if highlight:
            # Small off-centre ellipse to fake a glossy reflection.
            hr = r * 0.38
            hx = cx - r * 0.32
            hy = cy - r * 0.34
            self.canvas.create_oval(
                hx - hr, hy - hr * 0.7, hx + hr, hy + hr * 0.7, fill=highlight, outline="",
            )

    def _draw_overlay(self, title: str, subtitle: str) -> None:
        """Game-over card with a "Play Again" button drawn on the canvas."""
        card_w, card_h = 300, 180
        x1 = (CANVAS_WIDTH - card_w) / 2
        y1 = (BOARD_HEIGHT - card_h) / 2
        x2, y2 = x1 + card_w, y1 + card_h

        shadow = rounded_rect_points(x1 + 4, y1 + 6, x2 + 4, y2 + 6, 20)
        self.canvas.create_polygon(shadow, smooth=True, fill=SHADOW, outline="")
        card = rounded_rect_points(x1, y1, x2, y2, 20)
        self.canvas.create_polygon(card, smooth=True, fill=PANEL, outline="")

        self.canvas.create_text(
            CANVAS_WIDTH / 2, y1 + 46, text=title, fill=TEXT_PRIMARY, font=FONT_OVERLAY_TITLE,
        )
        self.canvas.create_text(
            CANVAS_WIDTH / 2, y1 + 74, text=subtitle, fill=TEXT_SECONDARY,
            font=FONT_OVERLAY_SUBTITLE,
        )

        btn_w, btn_h = 170, 44
        bx1 = CANVAS_WIDTH / 2 - btn_w / 2
        by1 = y2 - 66
        bx2, by2 = bx1 + btn_w, by1 + btn_h
        button = rounded_rect_points(bx1, by1, bx2, by2, 14)
        self.canvas.create_polygon(button, smooth=True, fill=ACCENT, outline="")
        self.canvas.create_text(
            (bx1 + bx2) / 2, (by1 + by2) / 2, text="Play Again", fill=TEXT_PRIMARY,
            font=FONT_BUTTON,
        )
        # The button is just canvas shapes, so clicks are hit-tested in _on_click.
        self.overlay_button_bbox = (bx1, by1, bx2, by2)


def _point_in_bbox(x: float, y: float, bbox: tuple[float, float, float, float]) -> bool:
    x1, y1, x2, y2 = bbox
    return x1 <= x <= x2 and y1 <= y <= y2


def main() -> None:
    ConnectFourApp().mainloop()


if __name__ == "__main__":
    main()
