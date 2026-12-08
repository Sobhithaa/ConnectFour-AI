"""Checks that alpha-beta is a correct optimisation of minimax.

Run with:  uv run python -m unittest discover tests
"""

from __future__ import annotations

import math
import unittest

from connect_four.board import COMPUTER, board_from_moves, create_board, drop_piece
from connect_four.heuristic import WIN_SCORE, terminal_value
from connect_four.search import (
    ALPHA_BETA,
    LEFT_TO_RIGHT,
    MINIMAX,
    SearchStats,
    alphabeta,
    choose_move,
    minimax,
)

# A spread of positions (columns played, human first), computer to move.
POSITIONS = ["", "3", "334", "33422", "3342243", "0123456", "334224351"]


class AlphaBetaMatchesMinimax(unittest.TestCase):
    def test_same_move_and_score(self) -> None:
        for moves in POSITIONS:
            board = board_from_moves(moves)
            for depth in range(1, 5):
                with self.subTest(moves=moves, depth=depth):
                    mm = choose_move(board, depth, MINIMAX)
                    ab = choose_move(board, depth, ALPHA_BETA)
                    self.assertEqual(mm.score, ab.score)
                    self.assertEqual(mm.column, ab.column)

    def test_move_order_does_not_change_the_value(self) -> None:
        for moves in POSITIONS:
            board = board_from_moves(moves)
            ordered = choose_move(board, 4, ALPHA_BETA)
            unordered = choose_move(board, 4, ALPHA_BETA, order=LEFT_TO_RIGHT)
            self.assertEqual(ordered.score, unordered.score, moves)

    def test_full_window_gives_exact_value_from_either_side(self) -> None:
        for moves in POSITIONS:
            board = board_from_moves(moves)
            for maximizing in (True, False):
                exact = minimax(board, 3, maximizing, SearchStats())
                pruned = alphabeta(board, 3, -math.inf, math.inf, maximizing, SearchStats())
                self.assertEqual(exact, pruned, (moves, maximizing))

    def test_bounds_never_beat_the_chosen_move(self) -> None:
        for moves in POSITIONS:
            board = board_from_moves(moves)
            exact = choose_move(board, 4, MINIMAX).column_scores
            result = choose_move(board, 4, ALPHA_BETA)
            for col, score in result.column_scores.items():
                if col in result.bounds:
                    # Upper bound: true value is no higher, and no better than the best.
                    self.assertGreaterEqual(score, exact[col])
                    self.assertLessEqual(score, result.score)
                else:
                    self.assertEqual(score, exact[col])


class PruningSavesWork(unittest.TestCase):
    def test_alphabeta_visits_fewer_nodes(self) -> None:
        for moves in POSITIONS:
            board = board_from_moves(moves)
            mm = choose_move(board, 4, MINIMAX)
            ab = choose_move(board, 4, ALPHA_BETA)
            self.assertLess(ab.stats.nodes, mm.stats.nodes, moves)
            self.assertGreater(ab.stats.cutoffs, 0, moves)
            self.assertEqual(mm.stats.cutoffs, 0)

    def test_minimax_visits_the_whole_tree(self) -> None:
        # Empty board, nobody can win within 3 plies: 1 + 7 + 49 + 343 nodes.
        result = choose_move(create_board(), 3, MINIMAX)
        self.assertEqual(result.stats.nodes, 1 + 7 + 7**2 + 7**3)
        self.assertEqual(result.stats.leaves, 7**3)


class PlaysSensibly(unittest.TestCase):
    def test_takes_an_immediate_win(self) -> None:
        # Computer has three in column 2 (rows 0-2); human pieces elsewhere.
        board = board_from_moves("02020")  # H0 C2 H0 C2 H0 -> C to move
        board[2][2] = COMPUTER
        for algorithm in (MINIMAX, ALPHA_BETA):
            result = choose_move(board, 3, algorithm)
            self.assertEqual(result.column, 2, algorithm)
            self.assertGreaterEqual(result.score, WIN_SCORE)

    def test_blocks_an_immediate_loss(self) -> None:
        board = board_from_moves("06162")  # human has 0,1,2 on the bottom row
        for algorithm in (MINIMAX, ALPHA_BETA):
            self.assertEqual(choose_move(board, 4, algorithm).column, 3, algorithm)

    def test_prefers_the_faster_win(self) -> None:
        board = board_from_moves("0202")
        board[2][2] = COMPUTER
        drop_piece(board, 2, COMPUTER)  # four in column 2
        # More depth left over = the win was found sooner = worth more.
        self.assertGreater(terminal_value(board, depth=3), terminal_value(board, depth=1))


if __name__ == "__main__":
    unittest.main()
