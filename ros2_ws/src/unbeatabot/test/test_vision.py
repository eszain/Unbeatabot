import glob
import os

import cv2

from unbeatabot.vision import MoveWatcher, find_board, find_move, warp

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
