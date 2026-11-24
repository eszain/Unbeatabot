"""Tic-tac-toe rules and move selection. Plain Python, no ROS.

A board is a 9-character string, ' ' for empty, read row by row.
Squares are numbered 1 to 9 in the same order (see README for the physical layout).
"""
from functools import lru_cache

EMPTY = ' '
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def other(player):
    return 'O' if player == 'X' else 'X'


def winner(board):
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def is_draw(board):
    return EMPTY not in board and winner(board) is None


def legal_moves(board):
    return [i + 1 for i, cell in enumerate(board) if cell == EMPTY]


@lru_cache(maxsize=None)
def _score(board, to_move, me):
    """Minimax value of the board for `me`: +1 win, 0 draw, -1 loss (faster wins score higher)."""
    win = winner(board)
    if win:
        return (1 if win == me else -1) * (1 + board.count(EMPTY))
    if EMPTY not in board:
        return 0
    scores = [_score(board[:i] + to_move + board[i + 1:], other(to_move), me)
              for i, cell in enumerate(board) if cell == EMPTY]
    return max(scores) if to_move == me else min(scores)


def best_move(board, player):
    """Return the square (1-9) that `player` should play next."""
    return max(legal_moves(board),
               key=lambda sq: _score(board[:sq - 1] + player + board[sq:], other(player), player))
