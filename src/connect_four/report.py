"""Turning search results into text, shared by the terminal tools and the GUI."""

from __future__ import annotations

from connect_four.board import COLS
from connect_four.heuristic import WIN_SCORE
from connect_four.search import SearchResult, SearchStats


def format_score(score: float, bound: bool = False) -> str:
    """Short label for a score: "+6", "-4", "WIN", "LOSS"; "≤" marks an upper bound."""
    if score >= WIN_SCORE:
        text = "WIN"
    elif score <= -WIN_SCORE:
        text = "LOSS"
    else:
        text = f"{score:+.0f}" if score else "0"
    return f"≤{text}" if bound else text


def format_column_scores(result: SearchResult) -> str:
    """Two aligned rows: column numbers and the score of each root move."""
    cells = []
    for col in range(COLS):
        if col in result.column_scores:
            cells.append(format_score(result.column_scores[col], col in result.bounds))
        else:
            cells.append("full")
    width = max(len(cell) for cell in cells) + 2
    header = "column " + "".join(f"{col:>{width}}" for col in range(COLS))
    scores = "score  " + "".join(f"{cell:>{width}}" for cell in cells)
    return f"{header}\n{scores}"


def format_stats(stats: SearchStats) -> str:
    text = f"{stats.nodes:,} nodes visited, {stats.leaves:,} leaves evaluated"
    if stats.cutoffs:
        text += f", {stats.cutoffs:,} cut-offs pruned {stats.pruned:,} moves"
    return f"{text}, {stats.seconds:.3f}s"


def savings(minimax_nodes: int, alphabeta_nodes: int) -> float:
    """Fraction of minimax's nodes that alpha-beta did not need to visit."""
    return 1 - alphabeta_nodes / minimax_nodes if minimax_nodes else 0.0
