"""Colours, fonts and board geometry for the GUI."""

from connect_four.board import COLS, ROWS

# --- Colours ---------------------------------------------------------------

BG = "#0f1117"
PANEL = "#181b24"
PANEL_HOVER = "#232734"
BOARD = "#3652d9"
SHADOW = "#05060a"
DIVIDER = "#2a2e3b"

HOLE_EMPTY = "#0c0e15"
HOLE_RIM = "#25306e"

HUMAN_MAIN = "#ff5470"
HUMAN_RIM = "#c81e43"
HUMAN_HIGHLIGHT = "#ffb3c1"

COMPUTER_MAIN = "#ffcb47"
COMPUTER_RIM = "#c98a00"
COMPUTER_HIGHLIGHT = "#fff3c4"

ACCENT = "#5865f2"
ACCENT_HOVER = "#4752c4"
TRACK = "#20232f"

TEXT_PRIMARY = "#f2f3f7"
TEXT_SECONDARY = "#9aa0ae"
TEXT_MUTED = "#636a7a"

# One colour per algorithm, used in the comparison bars.
MINIMAX_COLOR = "#e8735a"
ALPHA_BETA_COLOR = "#3ddc97"

# --- Board geometry (pixels) -------------------------------------------------

CELL_SIZE = 80
MARGIN = 20
PREVIEW_HEIGHT = 68  # strip above the board where the hover piece is shown
SCORE_STRIP_HEIGHT = 44  # strip below the board showing each column's score
PIECE_RADIUS = CELL_SIZE // 2 - 8

CANVAS_WIDTH = COLS * CELL_SIZE + 2 * MARGIN
BOARD_HEIGHT = PREVIEW_HEIGHT + ROWS * CELL_SIZE + 2 * MARGIN
CANVAS_HEIGHT = BOARD_HEIGHT + SCORE_STRIP_HEIGHT

SIDEBAR_WIDTH = 330

# --- Fonts -----------------------------------------------------------------

FONT_TITLE = ("Helvetica", 20, "bold")
FONT_BODY = ("Helvetica", 11)
FONT_SMALL = ("Helvetica", 10)
FONT_LABEL = ("Helvetica", 9, "bold")
FONT_BUTTON = ("Helvetica", 11, "bold")
FONT_STATUS = ("Helvetica", 12, "bold")
FONT_HEADING = ("Helvetica", 13, "bold")
FONT_NUMBER = ("Helvetica", 11, "bold")
FONT_SCORE = ("Helvetica", 12, "bold")
FONT_OVERLAY_TITLE = ("Helvetica", 21, "bold")
FONT_OVERLAY_SUBTITLE = ("Helvetica", 11)
