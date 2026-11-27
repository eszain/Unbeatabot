import glob
import os

import cv2
import pytest

from unbeatabot.vision import MoveWatcher, find_board, find_move, warp

IMAGES = os.path.join(os.path.dirname(__file__), 'images')


def cases():
    """[(name, expected, before, after)]: expected is (square, shape) read from the file name, or None."""
    out = []
    for before in sorted(glob.glob(os.path.join(IMAGES, '*_before.jpg'))):
        name = os.path.basename(before)[:-len('_before.jpg')]
        tag = name.split('_')[1]
        expected = None if tag == 'none' else (int(tag[0]), tag[1])
        out.append((name, expected, cv2.imread(before), cv2.imread(before.replace('_before', '_after'))))
    return out


def test_the_move_is_read_correctly_on_at_least_nine_in_ten():
    found = cases()
    assert len(found) >= 10
    right = [name for name, expected, before, after in found if find_move(before, after) == expected]
    assert len(right) / len(found) >= 0.9, f'only {len(right)} of {len(found)} read: {right}'


def test_the_board_corners_come_out_in_reading_order():
    _, _, before, _ = cases()[0]
    tl, tr, br, bl = find_board(before)
    assert tl[0] < tr[0] and bl[0] < br[0] and tl[1] < bl[1] and tr[1] < br[1]
    assert warp(before, find_board(before)).shape == (300, 300)


def test_no_board_in_the_picture_is_not_a_move():
    blank = cases()[0][2] * 0 + 160
    assert find_board(blank) is None
    assert find_move(blank, blank) is None


def test_the_watcher_waits_for_the_board_to_be_still_and_ignores_the_robots_piece():
    by_name = {name: (before, after) for name, _, before, after in cases()}
    before, after = by_name['00_5X']                      # the player (X) plays 5
    watcher = MoveWatcher('X', still=1.0)
    seen = [watcher.update(before, t) for t in (0.0, 0.5, 1.5)]
    assert seen == [None, None, None]                     # the first settled picture is only remembered
    assert watcher.update(after, 2.0) is None             # the board just changed: not still yet
    assert watcher.update(after, 2.5) is None
    assert watcher.update(after, 3.2) == 5                # still for a second: the move
    assert watcher.update(after, 4.5) is None             # and only once

    before, after = by_name['01_1O']                      # the robot (O) plays 1: not the player's
    watcher = MoveWatcher('X', still=1.0)
    for t in (0.0, 0.5, 1.5):
        watcher.update(before, t)
    results = [watcher.update(after, t) for t in (2.0, 3.2, 4.5)]
    assert results == [None, None, None]


def test_the_watcher_ignores_a_hand_over_the_board():
    by_name = {name: (before, after) for name, _, before, after in cases()}
    before, hand = by_name['10_none']
    watcher = MoveWatcher('X', still=1.0)
    for t in (0.0, 0.5, 1.5):
        watcher.update(before, t)
    assert [watcher.update(hand, t) for t in (2.0, 3.2, 4.5)] == [None, None, None]


def test_open_camera_reads_a_file_and_takes_a_device_number_as_text():
    from unbeatabot.camera_input import open_camera
    assert open_camera(os.path.join(IMAGES, '00_5X_before.jpg')).read()[0]
    assert not open_camera('99').isOpened()
