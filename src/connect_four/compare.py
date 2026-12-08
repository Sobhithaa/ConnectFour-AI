"""Benchmark: run minimax and alpha-beta on the same positions and compare.

For every position and depth both algorithms choose a move. The table shows
how many nodes each one visited and confirms they reached the same decision.
"""

from __future__ import annotations

import argparse

from connect_four.board import COMPUTER, HUMAN, board_from_moves, format_board, has_won
from connect_four.report import format_score, savings
from connect_four.search import ALPHA_BETA, LEFT_TO_RIGHT, MINIMAX, choose_move

# Positions are written as the columns played so far, human first. Each has an
# odd number of moves (or none), so it is the computer's turn.
DEFAULT_POSITIONS = {
    "Empty board": "",
    "Opening": "334",
    "Middle game": "3342243",
}

COLUMNS = [
    ("Depth", 5),
    ("Minimax nodes", 14),
    ("Alpha-beta nodes", 17),
    ("Saved", 7),
    ("α-β unordered", 14),
    ("Cut-offs", 9),
    ("Minimax time", 12),
    ("α-β time", 9),
    ("Same result", 15),
]


def row(*cells: str) -> str:
    return "  ".join(f"{cell:>{width}}" for cell, (_, width) in zip(cells, COLUMNS))


def compare_position(name: str, moves: str, max_depth: int) -> bool:
    """Print the comparison table for one position. True if all results matched."""
    board = board_from_moves(moves)
    if has_won(board, HUMAN) or has_won(board, COMPUTER):
        raise SystemExit(f"Position {name!r} ({moves}) is already won")

    print(f"\n{name}" + (f"  (moves: {moves})" if moves else ""))
    print("\n".join("    " + line for line in format_board(board).splitlines()))
    print()
    print(row(*(title for title, _ in COLUMNS)))
    print(row(*("-" * width for _, width in COLUMNS)))

    all_match = True
    for depth in range(1, max_depth + 1):
        mm = choose_move(board, depth, MINIMAX)
        ab = choose_move(board, depth, ALPHA_BETA)
        unordered = choose_move(board, depth, ALPHA_BETA, order=LEFT_TO_RIGHT)

        match = mm.column == ab.column and mm.score == ab.score == unordered.score
        all_match &= match
        verdict = f"yes: col {ab.column} {format_score(ab.score)}" if match else "NO"
        print(row(
            str(depth),
            f"{mm.stats.nodes:,}",
            f"{ab.stats.nodes:,}",
            f"{savings(mm.stats.nodes, ab.stats.nodes):.1%}",
            f"{unordered.stats.nodes:,}",
            f"{ab.stats.cutoffs:,}",
            f"{mm.stats.seconds:.3f}s",
            f"{ab.stats.seconds:.3f}s",
            verdict,
        ))
    return all_match


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-d", "--max-depth", type=int, default=6,
        help="search depths 1..N (default: 6; minimax gets slow beyond that)",
    )
    parser.add_argument(
        "-m", "--moves", action="append",
        help="compare on this position instead, given as columns played (human first), e.g. 3342",
    )
    args = parser.parse_args()
    if args.max_depth < 1:
        parser.error("max depth must be at least 1")

    positions = (
        {f"Position {i}": moves for i, moves in enumerate(args.moves, start=1)}
        if args.moves else DEFAULT_POSITIONS
    )

    print("Minimax vs alpha-beta pruning: the computer picks a move in each position.")
    print("Nodes = positions examined. 'α-β unordered' tries columns left to right")
    print("instead of centre first, showing that pruning depends on move order.")

    all_match = all([compare_position(name, moves, args.max_depth) for name, moves in positions.items()])

    print()
    print("Minimax examines about 7^d positions. Alpha-beta returns the identical")
    print("move and score; with perfect move ordering it needs only about 7^(d/2).")
    if not all_match:
        raise SystemExit("Mismatch: alpha-beta disagreed with minimax!")
