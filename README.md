# Connect Four: Minimax and Alpha-Beta Pruning

*Fundamentals of Artificial Intelligence mini project, M.Tech (AI), SRM Institute of Science and Technology.
Shared here by Sobhithaa S, with permission from the original author, Aravind ([@AravindCodesAllDay](https://github.com/AravindCodesAllDay)).*

You play Connect Four against a computer that chooses its moves by **minimax
search**. The project shows that **alpha-beta pruning** returns exactly the
same move as plain minimax while examining a small fraction of the game tree.

There are three ways to see this:

| Command | What it shows |
| --- | --- |
| `uv run connect-four-gui` | Play in a window. After every computer move, a side panel shows how many positions the search visited, how many branches it cut off, and (with **Compare** on) both algorithms side by side. |
| `uv run connect-four-compare` | A benchmark table: both algorithms on the same positions at depths 1 to 6, checking that they always agree. |
| `uv run connect-four` | Play in the terminal; each computer move prints its search statistics. |

## The algorithms

All the search code is in [`src/connect_four/search.py`](src/connect_four/search.py),
with `minimax()` and `alphabeta()` written side by side so you can compare
them line by line.

**Minimax.** The computer is MAX and wants a high score; the human is MIN and
wants a low score. From the current position the search tries every move, then
every reply, and so on until it has looked `depth` plies (single moves) ahead.
Positions where the game is over get a fixed score: a win, a loss or a draw.
Positions at the depth limit are scored by a heuristic
([`heuristic.py`](src/connect_four/heuristic.py)) that rewards open lines of 2
or 3 and control of the centre column. These scores are passed back up the
tree. At MAX nodes the search keeps the highest child score, and at MIN nodes
it keeps the lowest. Connect Four has 7 columns, so a depth-`d` search visits
about `7^d` positions.

**Alpha-beta pruning.** This computes the same value as minimax but carries
two numbers down the tree:

- `alpha`: the best score MAX can already guarantee elsewhere in the tree
- `beta`: the best score MIN can already guarantee elsewhere in the tree

When `alpha >= beta`, the current position cannot be reached with best play,
because one of the players already has a better option elsewhere. The search
stops looking at that position's remaining moves. This is called a *cut-off*.
Pruning never changes the result, only the amount of work. With good move
ordering it visits about `7^(d/2)` positions instead of `7^d`. The search
tries centre columns first, because they are usually the strongest moves.

Each search counts the nodes it visited, the leaves it evaluated, its
cut-offs, the moves it pruned and its running time (`SearchStats`), so the
two algorithms can be compared directly.

## Sample results

Output of `uv run connect-four-compare` for the empty board. The first move is
the computer's.

| Depth | Minimax nodes | Alpha-beta nodes | Saved | α-β, left-to-right order | Minimax time | α-β time |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 8 | 0.0% | 8 | 0.000s | 0.000s |
| 2 | 57 | 21 | 63.2% | 33 | 0.002s | 0.001s |
| 3 | 400 | 76 | 81.0% | 200 | 0.011s | 0.002s |
| 4 | 2,801 | 175 | 93.8% | 966 | 0.087s | 0.006s |
| 5 | 19,608 | 627 | 96.8% | 4,340 | 1.021s | 0.026s |
| 6 | 137,257 | 1,285 | 99.1% | 16,409 | 4.398s | 0.030s |

Both algorithms pick the same column with the same score at every depth. The
"left-to-right" column shows that alpha-beta prunes much less when the moves
are not ordered well.

## Using the GUI

- **Algorithm**: the algorithm the computer uses to choose its move.
- **Search depth**: how many plies ahead it looks. Plain minimax takes a few
  seconds at depth 6 and around half a minute at depth 7. Alpha-beta stays
  well under a second at both. The search runs in the background, so you can
  watch the node counter go up.
- **Compare**: also runs the other algorithm on every move. The panel then
  shows both node counts as bars and confirms that the two chose the same
  move.
- **Scores under the board**: the computer's score for each column after its
  last search. A score labelled *at most* is an upper bound. Alpha-beta
  stopped searching that column once it proved the column could not beat the
  best one, so it never needed the exact value.

## Terminal options

```
uv run connect-four --algorithm minimax --depth 5 --compare
uv run connect-four-compare --max-depth 7 --moves 3342243
```

`--moves` describes a position as the columns played so far, starting with
the human. For example, `3342243` means the human played column 3, the
computer played column 3, the human played column 4, and so on.

## Tests

```
uv run python -m unittest discover tests
```

The tests check that alpha-beta gives the same value and move as minimax on a
range of positions and depths, and that it visits fewer nodes. They also check
that every pruned column's upper bound really is an upper bound. Finally, they
check that the computer takes a winning move and blocks a losing one.

## Project layout

```
src/connect_four/
├── board.py        # board representation, moves, win detection
├── heuristic.py    # terminal scores (win/loss/draw) and the static evaluation
├── search.py       # minimax and alpha-beta, instrumented with SearchStats
├── report.py       # formatting scores and statistics as text
├── compare.py      # benchmark: minimax vs alpha-beta on the same positions
├── cli.py          # terminal game
└── gui/
    ├── app.py      # main window: board, input, turn flow, background search
    ├── analysis.py # side panel explaining each search
    ├── widgets.py  # rounded button, segmented control, status pill
    └── theme.py    # colours, fonts, geometry
tests/
└── test_search.py  # alpha-beta == minimax, pruning saves work, sensible play
```
