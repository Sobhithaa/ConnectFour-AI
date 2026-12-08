"""Board representation and game rules.

The board is a list of ROWS rows, each COLS cells wide. Row 0 is the
*bottom* row, so a dropped piece lands in the lowest empty row of its column.
"""

from __future__ import annotations

ROWS = 6
COLS = 7
CONNECT = 4  # pieces in a line needed to win

# Cell values
EMPTY = 0
HUMAN = 1
COMPUTER = 2

Board = list[list[int]]
Line = tuple[tuple[int, int], ...]


def _all_lines() -> list[Line]:
    """Every run of CONNECT cells that could hold a win, as (row, col) pairs."""
    # Horizontal, vertical, diagonal up-right, diagonal down-right
    directions = [(0, 1), (1, 0), (1, 1), (-1, 1)]
    lines = []
    for row in range(ROWS):
        for col in range(COLS):
            for d_row, d_col in directions:
                end_row = row + d_row * (CONNECT - 1)
                end_col = col + d_col * (CONNECT - 1)
                if 0 <= end_row < ROWS and 0 <= end_col < COLS:
                    lines.append(
                        tuple((row + d_row * i, col + d_col * i) for i in range(CONNECT))
                    )
    return lines


# Computed once; used by both win detection and the AI's evaluation.
LINES: list[Line] = _all_lines()

def create_board() -> Board:
    return [[EMPTY] * COLS for _ in range(ROWS)]


def board_from_moves(moves: str, first: int = HUMAN) -> Board:
    """Build a position from a string of column digits, e.g. "3324".

    Players alternate starting with `first`. Handy for tests and benchmarks.
    """
    board = create_board()
    piece = first
    for char in moves:
        drop_piece(board, int(char), piece)
        piece = opponent_of(piece)
    return board


def copy_board(board: Board) -> Board:
    return [row[:] for row in board]


def opponent_of(piece: int) -> int:
    return HUMAN if piece == COMPUTER else COMPUTER


def is_column_open(board: Board, col: int) -> bool:
    return board[ROWS - 1][col] == EMPTY


def open_columns(board: Board) -> list[int]:
    return [col for col in range(COLS) if is_column_open(board, col)]


def next_open_row(board: Board, col: int) -> int:
    for row in range(ROWS):
        if board[row][col] == EMPTY:
            return row
    raise ValueError(f"Column {col} is full")


def drop_piece(board: Board, col: int, piece: int) -> int:
    """Drop `piece` into `col` and return the row it landed in."""
    row = next_open_row(board, col)
    board[row][col] = piece
    return row


def format_board(board: Board) -> str:
    """Text picture of the board, column numbers on top, X = human, O = computer."""
    symbols = {EMPTY: ".", HUMAN: "X", COMPUTER: "O"}
    lines = ["  ".join(str(col) for col in range(COLS))]
    for row in reversed(board):  # row 0 is the bottom, so print it last
        lines.append("  ".join(symbols[cell] for cell in row))
    return "\n".join(lines)


def has_won(board: Board, piece: int) -> bool:
    return any(all(board[r][c] == piece for r, c in line) for line in LINES)


def is_full(board: Board) -> bool:
    return not open_columns(board)
