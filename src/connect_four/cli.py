"""Play Connect Four in the terminal and see what the computer's search did."""

from __future__ import annotations

import argparse

from connect_four.board import (
    COLS,
    COMPUTER,
    HUMAN,
    Board,
    create_board,
    drop_piece,
    format_board,
    has_won,
    is_column_open,
    is_full,
)
from connect_four.report import format_column_scores, format_stats, savings
from connect_four.search import ALGORITHMS, ALPHA_BETA, MINIMAX, SearchResult, choose_move

ALGORITHM_FLAGS = {"minimax": MINIMAX, "alphabeta": ALPHA_BETA}


def prompt_int(prompt: str, low: int, high: int) -> int:
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and low <= int(raw) <= high:
            return int(raw)
        print(f"Please enter a number between {low} and {high}.")


def print_board(board: Board) -> None:
    print()
    print("\n".join("  " + line for line in format_board(board).splitlines()))
    print()


def explain(result: SearchResult) -> None:
    print(f"Computer ({result.algorithm}, depth {result.depth}) plays column {result.column}.")
    print("\n".join("  " + line for line in format_column_scores(result).splitlines()))
    print(f"  {format_stats(result.stats)}")
    if result.bounds:
        print("  ≤ = upper bound: alpha-beta proved this move is no better than the best one")


def compare(results: dict[str, SearchResult]) -> None:
    mm, ab = results[MINIMAX], results[ALPHA_BETA]
    same = "same move" if mm.column == ab.column and mm.score == ab.score else "DIFFERENT move"
    print(
        f"  Compared: minimax {mm.stats.nodes:,} nodes ({mm.stats.seconds:.3f}s) vs "
        f"alpha-beta {ab.stats.nodes:,} nodes ({ab.stats.seconds:.3f}s) -- "
        f"{savings(mm.stats.nodes, ab.stats.nodes):.1%} fewer, {same}"
    )


def play(algorithm: str, depth: int, human_first: bool, show_comparison: bool) -> None:
    print("Connect Four -- you are X, the computer is O.")
    print(f"The computer uses {algorithm} searching {depth} moves ahead.")
    turn = HUMAN if human_first else COMPUTER

    board = create_board()
    print_board(board)

    while not is_full(board):
        if turn == HUMAN:
            col = prompt_int(f"Your move (0-{COLS - 1}): ", 0, COLS - 1)
            if not is_column_open(board, col):
                print("That column is full. Choose another.")
                continue
        else:
            print("Computer is thinking...")
            others = [a for a in ALGORITHMS if a != algorithm] if show_comparison else []
            results = {a: choose_move(board, depth, a) for a in [algorithm, *others]}
            explain(results[algorithm])
            if show_comparison:
                compare(results)
            col = results[algorithm].column

        drop_piece(board, col, turn)
        print_board(board)

        if has_won(board, turn):
            print("You win!" if turn == HUMAN else "Computer wins!")
            return
        turn = COMPUTER if turn == HUMAN else HUMAN

    print("It's a draw!")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-a", "--algorithm", choices=ALGORITHM_FLAGS, default="alphabeta",
        help="search algorithm the computer uses (default: alphabeta)",
    )
    parser.add_argument(
        "-d", "--depth", type=int, default=5,
        help="how many moves (plies) ahead the computer searches (default: 5)",
    )
    parser.add_argument(
        "-c", "--compare", action="store_true",
        help="also run the other algorithm each turn and compare the work done",
    )
    parser.add_argument(
        "--computer-first", action="store_true", help="let the computer make the first move",
    )
    args = parser.parse_args()
    if args.depth < 1:
        parser.error("depth must be at least 1")

    try:
        play(ALGORITHM_FLAGS[args.algorithm], args.depth, not args.computer_first, args.compare)
    except (KeyboardInterrupt, EOFError):
        print("\nThanks for playing!")
