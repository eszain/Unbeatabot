import glob
import os

import cv2
import numpy as np

from unbeatabot.vision import MoveWatcher, find_board, find_move, read_board, warp

IMAGES = os.path.join(os.path.dirname(__file__), 'images')


def cases():
    """[(name, expected, corners, before, after)] from every folder under images/.

    A case is NN_<square><shape>_before.jpg and _after.jpg (NN_none_* when nothing should be read).
    The board's corners come from NN_<tag>_empty.jpg, or from the folder's empty.jpg.
    """
    out = []
    for before in sorted(glob.glob(os.path.join(IMAGES, '**', '*_before.jpg'), recursive=True)):
        stem = before[:-len('_before.jpg')]
        tag = os.path.basename(stem).split('_')[1]
        expected = None if tag == 'none' else (int(tag[0]), tag[1])
        empty = stem + '_empty.jpg' if os.path.exists(stem + '_empty.jpg') else \
            os.path.join(os.path.dirname(before), 'empty.jpg')
        out.append((os.path.relpath(stem, IMAGES), expected, find_board(cv2.imread(empty)),
                    cv2.imread(before), cv2.imread(stem + '_after.jpg')))
    return out


def test_the_move_is_read_correctly_on_at_least_nine_in_ten():
    found = cases()
    assert len(found) >= 10
    wrong = [(name, expected, find_move(before, after, corners)) for name, expected, corners, before, after in found
             if corners is None or find_move(before, after, corners) != expected]
    assert len(wrong) <= 0.1 * len(found), f'{len(wrong)} of {len(found)} read wrong: {wrong}'


def test_the_board_corners_come_out_in_reading_order():
    for name, _, corners, before, _ in cases():
        assert corners is not None, name
        tl, tr, br, bl = corners
        assert tl[0] < tr[0] and bl[0] < br[0] and tl[1] < bl[1] and tr[1] < br[1], name
    assert warp(before, corners).shape == (450, 450)


def test_no_board_in_the_picture_is_not_found():
    blank = cases()[0][3] * 0 + 160
    assert find_board(blank) is None


def _watcher(name, player):
    case = next(c for c in cases() if c[0].endswith(name))
    watcher = MoveWatcher(player, still=1.0)
    watcher.corners = case[2]                 # as found on the empty board at the start
    return watcher, case[3], case[4]


def test_the_watcher_waits_for_the_board_to_be_still_and_reads_the_players_piece():
    watcher, before, after = _watcher('00_5X', 'X')                 # the player (X) plays 5
    assert [watcher.update(before, t) for t in (0.0, 0.5, 1.5)] == [None] * 3   # only remembered
    assert watcher.update(after, 2.0) is None             # the board just changed: not still yet
    assert watcher.update(after, 2.5) is None
    assert watcher.update(after, 3.2) == 5                # still for a second: the move
    assert watcher.update(after, 4.5) is None             # and only once


def test_the_watcher_ignores_the_robots_piece_and_a_hand():
    watcher, before, after = _watcher('01_1O', 'X')                 # the robot (O) plays 1
    for t in (0.0, 0.5, 1.5):
        watcher.update(before, t)
    assert [watcher.update(after, t) for t in (2.0, 3.2, 4.5)] == [None] * 3
    watcher, before, hand = _watcher('10_none', 'X')
    for t in (0.0, 0.5, 1.5):
        watcher.update(before, t)
    assert [watcher.update(hand, t) for t in (2.0, 3.2, 4.5)] == [None] * 3


def test_the_watcher_finds_the_board_itself_on_the_first_frame():
    case = next(c for c in cases() if c[0].endswith('00_5X'))
    empty = cv2.imread(os.path.join(IMAGES, case[0] + '_empty.jpg'))
    watcher = MoveWatcher('X')
    watcher.update(empty, 0.0)
    assert (abs(watcher.corners - case[2]) < 1).all()


def test_open_camera_reads_a_file_and_takes_a_device_number_as_text():
    from unbeatabot.camera_input import open_camera
    assert open_camera(os.path.join(IMAGES, cases()[0][0] + '_before.jpg')).read()[0]
    assert not open_camera('99').isOpened()


# ---- The whole board and the wrong moves, on pictures drawn here (no photo files needed) ----

def _flat(pieces, extra=()):
    """A flat white sheet with a grid and black tokens. pieces is {square: 'X' or 'O'};
    extra is [(square, shape, dx, dy)]: more tokens, moved by (dx, dy) pixels, drawn on top."""
    img = np.full((450, 450, 3), 245, np.uint8)
    for k in (150, 300):
        cv2.line(img, (k, 0), (k, 450), (150, 150, 150), 2)
        cv2.line(img, (0, k), (450, k), (150, 150, 150), 2)
    for square, shape, dx, dy in [(s, p, 0, 0) for s, p in pieces.items()] + list(extra):
        row, col = divmod(square - 1, 3)
        x, y = col * 150 + 75 + dx, row * 150 + 75 + dy
        if shape == 'O':
            cv2.circle(img, (x, y), 38, (15, 15, 15), -1)
        else:
            cv2.line(img, (x - 36, y - 36), (x + 36, y + 36), (15, 15, 15), 20)
            cv2.line(img, (x - 36, y + 36), (x + 36, y - 36), (15, 15, 15), 20)
    return img


def _scene(flat, brightness=0, seed=0, hand=False):
    """The sheet on a darker table, seen at a slight angle, with a little noise.
    hand=True lays a big dark shape over the middle of the board."""
    table = np.full((600, 800, 3), (50, 90, 130), np.uint8)
    corners = np.array([[230, 110], [590, 150], [620, 500], [180, 540]], np.float32)
    flat_corners = np.array([[0, 0], [450, 0], [450, 450], [0, 450]], np.float32)
    out = cv2.warpPerspective(flat, cv2.getPerspectiveTransform(flat_corners, corners), (800, 600),
                              dst=table, borderMode=cv2.BORDER_TRANSPARENT)
    if hand:
        cv2.rectangle(out, (300, 250), (520, 420), (40, 60, 90), -1)
    out = out.astype(np.int16) + brightness + np.random.default_rng(seed).normal(0, 2, out.shape).astype(np.int16)
    return np.clip(out, 0, 255).astype(np.uint8)


def _show(watcher, picture, start):
    """Feed one still picture for a few seconds from time `start`; return (squares read, messages)."""
    squares, messages = [], []
    for t in (0.0, 0.5, 1.5, 2.0, 2.5):
        square = watcher.update(picture, start + t)
        if square is not None:
            squares.append(square)
        if watcher.message:
            messages.append(watcher.message)
    return squares, messages


def _game(player='X'):
    watcher = MoveWatcher(player, still=1.0)
    assert _show(watcher, _scene(_flat({})), 0.0) == ([], [])
    assert watcher.board == ' ' * 9
    return watcher


def test_read_board_gives_the_nine_characters():
    empty = _scene(_flat({}))
    corners = find_board(empty)
    for pieces in ({}, {1: 'X', 5: 'O', 9: 'X'}, {2: 'O', 3: 'X', 7: 'O', 8: 'X'}):
        board = read_board(warp(empty, corners), warp(_scene(_flat(pieces), brightness=10, seed=3), corners))
        assert board == ''.join(pieces.get(i, ' ') for i in range(1, 10))


def test_the_watcher_follows_a_game_and_keeps_the_board():
    watcher = _game('X')
    assert _show(watcher, _scene(_flat({5: 'X'}), seed=1), 10.0) == ([5], [])
    assert watcher.board == '    X    '
    assert _show(watcher, _scene(_flat({5: 'X', 1: 'O'}), seed=2), 20.0) == ([], [])   # the robot's move
    assert watcher.board == 'O   X    '
    assert _show(watcher, _scene(_flat({5: 'X', 1: 'O', 9: 'X'}), brightness=15, seed=3), 30.0) == ([9], [])
    assert watcher.board == 'O   X   X'


def test_two_new_pieces_are_not_a_move():
    watcher = _game()
    squares, messages = _show(watcher, _scene(_flat({2: 'X', 3: 'O'}), seed=1), 10.0)
    assert squares == [] and len(messages) == 1 and '2 new pieces' in messages[0]
    assert watcher.board == ' ' * 9


def test_a_piece_that_disappears_or_changes_shape_is_not_a_move():
    watcher = _game()
    _show(watcher, _scene(_flat({5: 'X'}), seed=1), 10.0)
    _show(watcher, _scene(_flat({5: 'X', 1: 'O'}), seed=2), 20.0)
    squares, messages = _show(watcher, _scene(_flat({1: 'O'}), seed=3), 30.0)      # the X on 5 is gone
    assert squares == [] and len(messages) == 1 and 'square 5 disappeared' in messages[0]
    squares, messages = _show(watcher, _scene(_flat({5: 'O', 1: 'O'}), seed=4), 40.0)   # 5 became an O
    assert squares == [] and len(messages) == 1 and 'square 5 changed shape to O' in messages[0]
    assert watcher.board == 'O   X    '                                             # nothing was accepted


def test_a_new_piece_on_an_occupied_square_is_not_a_move():
    watcher = _game()
    _show(watcher, _scene(_flat({5: 'O'}), seed=1), 10.0)
    squares, messages = _show(watcher, _scene(_flat({5: 'O'}, extra=[(5, 'O', 30, 0)]), seed=2), 20.0)
    assert squares == [] and len(messages) == 1 and 'sits on square 5' in messages[0]


def test_taking_every_piece_off_starts_a_new_game():
    watcher = _game()
    _show(watcher, _scene(_flat({5: 'X'}), seed=1), 10.0)
    _show(watcher, _scene(_flat({5: 'X', 1: 'O'}), seed=2), 20.0)
    squares, messages = _show(watcher, _scene(_flat({}), seed=3), 30.0)
    assert squares == [] and len(messages) == 1 and 'new game' in messages[0]
    assert watcher.board == ' ' * 9
    assert _show(watcher, _scene(_flat({4: 'X'}), seed=4), 40.0) == ([4], [])


def test_a_hand_over_the_board_says_nothing():
    watcher = _game()
    assert _show(watcher, _scene(_flat({5: 'X'}), seed=1, hand=True), 10.0) == ([], [])
    assert watcher.board == ' ' * 9


def test_the_board_is_found_with_bold_grid_lines_to_its_edges():
    flat = np.full((450, 450, 3), 245, np.uint8)
    for k in (150, 300):                        # black marker lines, as drawn on the lab board
        cv2.line(flat, (k, 0), (k, 450), (20, 20, 20), 8)
        cv2.line(flat, (0, k), (450, k), (20, 20, 20), 8)
    corners = find_board(_scene(flat))
    assert corners is not None
    assert np.abs(corners - np.float32([[230, 110], [590, 150], [620, 500], [180, 540]])).max() < 6
