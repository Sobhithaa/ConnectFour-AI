"""Scoring positions for the search.

All scores are from the computer's point of view: the computer is MAX and
wants a high score, the human is MIN and wants a low one. The game is
zero-sum, so one number describes the position for both players.
"""

from __future__ import annotations

from connect_four.board import COLS, COMPUTER, HUMAN, LINES, ROWS, Board, is_full

# A finished game is worth far more than any heuristic score can reach.
WIN_SCORE = 1_000_000

# Value of an open line (no enemy pieces in it) holding 0, 1, 2 or 3 of
# your own pieces. Four in a line is a win, handled by terminal_value().
LINE_WEIGHTS = (0, 0, 2, 5)

# Centre cells belong to the most lines, so owning them is worth extra.
CENTRE_WEIGHT = 3


def winner(board: Board) -> int | None:
    """The piece that has four in a line, or None."""
    for (r1, c1), (r2, c2), (r3, c3), (r4, c4) in LINES:
        piece = board[r1][c1]
        if piece and piece == board[r2][c2] == board[r3][c3] == board[r4][c4]:
            return piece
    return None


def terminal_value(board: Board, depth: int) -> float | None:
    """Score of a finished game, or None if the game is still going.

    `depth` is how many plies the search had left. Adding it to a win (and
    subtracting it from a loss) makes the computer prefer the fastest win and
    the slowest loss.
    """
    won = winner(board)
    if won == COMPUTER:
        return WIN_SCORE + depth
    if won == HUMAN:
        return -(WIN_SCORE + depth)
    if is_full(board):
        return 0  # draw
    return None


def evaluate(board: Board) -> int:
    """Heuristic estimate of an unfinished position (static evaluation).

    Used at the search horizon, where we stop looking ahead and must guess.
    """
    centre = [board[row][COLS // 2] for row in range(ROWS)]
    score = CENTRE_WEIGHT * (centre.count(COMPUTER) - centre.count(HUMAN))

    for line in LINES:
        cells = [board[r][c] for r, c in line]
        computer = cells.count(COMPUTER)
        human = cells.count(HUMAN)
        if human == 0:
            score += LINE_WEIGHTS[computer]
        elif computer == 0:
            score -= LINE_WEIGHTS[human]
        # A line holding both colours can never be won by either: worth 0.
    return score
