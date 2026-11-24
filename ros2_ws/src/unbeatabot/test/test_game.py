from unbeatabot.game import EMPTY, best_move, is_draw, legal_moves, other, winner


def test_winner_rows_columns_diagonals():
    assert winner('XXX      ') == 'X'
    assert winner('O  O  O  ') == 'O'
    assert winner('X   X   X') == 'X'
    assert winner('  O O O  ') == 'O'
    assert winner('XOXOXOOXO') is None


def test_draw_only_when_full_without_winner():
    assert is_draw('XOXXOOOXX')
    assert not is_draw('XOXXOOOX ')
    assert not is_draw('XXXOO OO ')


def test_robot_takes_win_and_blocks():
    assert best_move('XX OO    ', 'X') == 3      # wins on square 3
    assert best_move('XX O     ', 'O') == 3      # blocks square 3


def _robot_never_loses(board, robot, to_move):
    """Play every possible human reply against the robot; fail if the human can ever win."""
    win = winner(board)
    if win:
        assert win == robot, f'robot lost on {board!r}'
        return
    if is_draw(board):
        return
    if to_move == robot:
        square = best_move(board, robot)
        assert board[square - 1] == EMPTY
        nxt = board[:square - 1] + robot + board[square:]
        _robot_never_loses(nxt, robot, other(robot))
    else:
        for square in legal_moves(board):
            nxt = board[:square - 1] + to_move + board[square:]
            _robot_never_loses(nxt, robot, robot)


def test_robot_never_loses_as_x_or_o():
    _robot_never_loses(EMPTY * 9, 'X', 'X')   # X always moves first
    _robot_never_loses(EMPTY * 9, 'O', 'X')
