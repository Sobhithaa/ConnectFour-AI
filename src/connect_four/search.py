"""Minimax and alpha-beta pruning, side by side.

Both functions compute the same thing -- the minimax value of a position
searched `depth` plies (single moves) ahead -- and differ only in how much of
the game tree they look at:

* `minimax` visits every node of the tree.
* `alphabeta` carries a window (alpha, beta) of scores that are still
  relevant and stops exploring a node's children as soon as it is clear the
  node cannot affect the final decision ("pruning").

    alpha -- the best score MAX (the computer) is already guaranteed
             elsewhere in the tree. MAX ignores anything worse.
    beta  -- the best score MIN (the human) is already guaranteed
             elsewhere in the tree. MIN ignores anything worse (higher).

When alpha >= beta the current node is irrelevant: the player who would steer
the game here has a better option elsewhere, so the remaining children are
skipped. That is a cut-off.

Every call updates a SearchStats so the two algorithms can be compared.
"""

from __future__ import annotations

import math
import time
from collections.abc import Iterator
from dataclasses import dataclass, field

from connect_four.board import (
    COLS,
    COMPUTER,
    HUMAN,
    Board,
    copy_board,
    drop_piece,
    is_column_open,
)
from connect_four.heuristic import evaluate, terminal_value

MINIMAX = "Minimax"
ALPHA_BETA = "Alpha-Beta"
ALGORITHMS = (MINIMAX, ALPHA_BETA)

# Centre columns first. Good moves found early make alpha-beta prune more;
# plain minimax visits everything regardless of order.
CENTRE_FIRST = sorted(range(COLS), key=lambda col: abs(col - COLS // 2))
LEFT_TO_RIGHT = list(range(COLS))


@dataclass
class SearchStats:
    nodes: int = 0  # positions visited (every call of the search function)
    leaves: int = 0  # positions scored statically: game over or depth 0
    cutoffs: int = 0  # times alpha >= beta stopped a node early
    pruned: int = 0  # moves left unexplored because of those cut-offs
    seconds: float = 0.0


@dataclass
class SearchResult:
    algorithm: str
    depth: int
    column: int  # the move chosen
    score: float  # its minimax value
    # The value returned for each root move. With alpha-beta, a move that
    # could not beat the best one found so far gets only an upper bound
    # ("at most this good"), not its exact value; those are listed in `bounds`.
    column_scores: dict[int, float]
    bounds: set[int] = field(default_factory=set)
    stats: SearchStats = field(default_factory=SearchStats)


def children(board: Board, piece: int, order: list[int]) -> Iterator[Board]:
    """Each position reachable by `piece` playing one legal move."""
    for col in order:
        if is_column_open(board, col):
            child = copy_board(board)
            drop_piece(child, col, piece)
            yield child


def minimax(
    board: Board,
    depth: int,
    maximizing: bool,
    stats: SearchStats,
    order: list[int] = CENTRE_FIRST,
) -> float:
    """Exact minimax value of `board`, looking `depth` plies ahead."""
    stats.nodes += 1

    terminal = terminal_value(board, depth)
    if terminal is not None or depth == 0:
        stats.leaves += 1
        return terminal if terminal is not None else evaluate(board)

    if maximizing:  # computer to move: take the highest child value
        value = -math.inf
        for child in children(board, COMPUTER, order):
            value = max(value, minimax(child, depth - 1, False, stats, order))
        return value
    else:  # human to move: assume they take the lowest child value
        value = math.inf
        for child in children(board, HUMAN, order):
            value = min(value, minimax(child, depth - 1, True, stats, order))
        return value


def alphabeta(
    board: Board,
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
    stats: SearchStats,
    order: list[int] = CENTRE_FIRST,
) -> float:
    """Minimax value of `board`, skipping branches that cannot matter.

    Returns the exact minimax value when it lies strictly between alpha and
    beta. Otherwise the result is only a bound: <= alpha means "no better than
    alpha", >= beta means "at least beta" -- either way the caller will not
    choose this branch, so the exact value is never needed.
    """
    stats.nodes += 1

    terminal = terminal_value(board, depth)
    if terminal is not None or depth == 0:
        stats.leaves += 1
        return terminal if terminal is not None else evaluate(board)

    if maximizing:
        value = -math.inf
        moves = list(children(board, COMPUTER, order))
        for i, child in enumerate(moves):
            value = max(value, alphabeta(child, depth - 1, alpha, beta, False, stats, order))
            alpha = max(alpha, value)
            if alpha >= beta:
                # Beta cut-off: this node already scores >= beta, but MIN has
                # a way to hold MAX to beta elsewhere, so MIN never comes here.
                stats.cutoffs += 1
                stats.pruned += len(moves) - i - 1
                break
        return value
    else:
        value = math.inf
        moves = list(children(board, HUMAN, order))
        for i, child in enumerate(moves):
            value = min(value, alphabeta(child, depth - 1, alpha, beta, True, stats, order))
            beta = min(beta, value)
            if alpha >= beta:
                # Alpha cut-off: this node already scores <= alpha, but MAX
                # can guarantee alpha elsewhere, so MAX never comes here.
                stats.cutoffs += 1
                stats.pruned += len(moves) - i - 1
                break
        return value


def choose_move(
    board: Board,
    depth: int,
    algorithm: str = ALPHA_BETA,
    order: list[int] = CENTRE_FIRST,
    stats: SearchStats | None = None,
) -> SearchResult:
    """Search every computer move from `board` and return the best one.

    This is the root of the tree (a MAX node) written out so we can record
    the score of each column. Ties go to the column searched first, so both
    algorithms always pick the same move. Pass `stats` to watch the counters
    while the search runs (e.g. from another thread).
    """
    if depth < 1:
        raise ValueError("depth must be at least 1")
    if algorithm not in ALGORITHMS:
        raise ValueError(f"unknown algorithm {algorithm!r}")

    stats = stats if stats is not None else SearchStats()
    start = time.perf_counter()
    stats.nodes += 1  # the root itself

    best_col: int | None = None
    best_score = -math.inf
    column_scores: dict[int, float] = {}
    bounds: set[int] = set()

    for col in order:
        if not is_column_open(board, col):
            continue
        child = copy_board(board)
        drop_piece(child, col, COMPUTER)

        if algorithm == MINIMAX:
            score = minimax(child, depth - 1, False, stats, order)
        else:
            # alpha = the best we already have: the human's replies only need
            # to be searched far enough to show this move is no better.
            alpha = best_score
            score = alphabeta(child, depth - 1, alpha, math.inf, False, stats, order)
            if best_col is not None and score <= alpha:
                bounds.add(col)

        column_scores[col] = score
        if score > best_score:
            best_col, best_score = col, score

    if best_col is None:
        raise ValueError("No move available: the board is full")

    stats.seconds = time.perf_counter() - start
    return SearchResult(algorithm, depth, best_col, best_score, column_scores, bounds, stats)
