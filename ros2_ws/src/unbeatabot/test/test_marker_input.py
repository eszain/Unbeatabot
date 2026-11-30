"""The board readings marker_input sends, from hand-made markers and from synthetic camera pictures."""
import numpy as np
import pytest

pytest.importorskip('cv2')

from test_markers import scene  # noqa: E402
from unbeatabot.marker_input import BoardReader, misplaced  # noqa: E402
from unbeatabot.markers import Layout, Marker, detect, square_centre  # noqa: E402

LAYOUT = Layout.load()
EMPTY_BOARD = ' ' * 9


def marker(marker_id, centre):
    return Marker(marker_id, np.array([centre + np.array(c) for c in [(-5, -5), (5, -5), (5, 5), (-5, 5)]], float))


def view(hidden=(), tokens=(), moved=None):
    """Markers as a camera straight above would see them, squares 100 pixels wide.

    hidden: squares whose marker is covered. tokens: [(id, square)]. moved: {square: pixel}.
    """
    seen = {i: marker(i, np.array(xy, float)) for i, xy in
            zip(LAYOUT.corner_ids, [(-35, -35), (335, -35), (335, 335), (-35, 335)])}
    for square, marker_id in enumerate(LAYOUT.square_ids, start=1):
        if square not in hidden:
            centre = (moved or {}).get(square, square_centre(square, 100.0))
            seen[marker_id] = marker(marker_id, np.array(centre, float))
    for marker_id, square in tokens:
        seen[marker_id] = marker(marker_id, np.array(square_centre(square, 100.0)) + (6, -18))   # on top: shifted
    return seen


def settled(reader, seen, now=0.0):
    reader.update(seen, now)
    return reader.update(seen, now + reader.still)


def test_hidden_square_markers_are_occupied_squares():
    reader = BoardReader(LAYOUT)
    assert settled(reader, view()) == EMPTY_BOARD
    assert settled(reader, view(hidden=[1, 5]), 1.0) == '?   ?    '


def test_a_tokens_marker_says_its_shape():
    reader = BoardReader(LAYOUT)
    settled(reader, view())
    x, o = LAYOUT.x_ids[0], LAYOUT.o_ids[0]
    assert settled(reader, view(hidden=[1, 5], tokens=[(x, 1), (o, 5)]), 1.0) == 'X   O    '


def test_a_token_held_over_a_visible_square_or_off_the_board_changes_nothing():
    reader = BoardReader(LAYOUT)
    settled(reader, view())
    held = view(tokens=[(LAYOUT.x_ids[0], 5)])
    held[LAYOUT.o_ids[0]] = marker(LAYOUT.o_ids[0], np.array((600.0, 150.0)))      # in the tray
    assert settled(reader, held, 1.0) == EMPTY_BOARD
    del held[LAYOUT.square_ids[0]]
    assert settled(reader, held, 2.0) == '?        '       # the tray token is not put on square 1


def test_nothing_is_sent_until_the_squares_hold_still():
    reader = BoardReader(LAYOUT, still=0.5)
    assert reader.update(view(), 0.0) is None
    assert reader.update(view(), 0.4) is None
    assert reader.update(view(), 0.5) == EMPTY_BOARD
    assert reader.update(view(hidden=[2]), 0.6) is None
    assert reader.changing == {2}
    assert reader.update(view(), 0.7) is None              # a flash of cover never gets out
    assert reader.update(view(), 1.2) == EMPTY_BOARD


def test_a_weak_token_marker_keeps_its_shape_while_the_square_stays_covered():
    reader = BoardReader(LAYOUT)
    settled(reader, view())
    x = LAYOUT.x_ids[0]
    assert settled(reader, view(hidden=[1], tokens=[(x, 1)]), 1.0) == 'X        '
    assert reader.update(view(hidden=[1]), 2.0) == 'X        '
    assert settled(reader, view(), 3.0) == EMPTY_BOARD
    assert settled(reader, view(hidden=[1]), 4.0) == '?        '


def test_without_the_corner_markers_nothing_is_sent():
    reader = BoardReader(LAYOUT)
    seen = view()
    for marker_id in LAYOUT.corner_ids[:3]:
        del seen[marker_id]
    assert settled(reader, seen) is None
    assert '1 of its 4 corner markers' in reader.problem(seen)
    assert settled(reader, {}, 1.0) is None


def test_a_square_marker_in_the_wrong_place_reads_as_occupied():
    # as in the lab on 11-27: square 7's marker was out at a corner of the board
    reader = BoardReader(LAYOUT)
    wrong = view(moved={7: (-35, 335)})
    assert misplaced({s: wrong[i].centre for s, i in enumerate(LAYOUT.square_ids, 1)}) == {7}
    assert settled(reader, wrong) == '      ?  ' and reader.wrong == {7}
    few = view(hidden=[1, 2, 3, 4], moved={7: (-35, 335)})  # too few markers to check: still not trusted
    assert settled(reader, few, 1.0)[6] == '?'
    assert settled(reader, view(), 2.0) == EMPTY_BOARD and not reader.wrong


@pytest.mark.parametrize('tokens, board', [
    ({}, EMPTY_BOARD),
    ({1: (30, 0), 5: (20, 40)}, 'O   X    '),
    ({3: (31, 10), 7: (21, 130), 9: (32, 0)}, '  O   X O'),
])
def test_synthetic_camera_pictures_are_read(tokens, board):
    reader = BoardReader(LAYOUT)
    settled(reader, detect(scene({})))
    assert settled(reader, detect(scene(tokens)), 1.0) == board


def test_a_covered_square_in_a_picture_is_occupied():
    reader = BoardReader(LAYOUT)
    picture = scene({}, hidden=(LAYOUT.square_ids[4],))
    assert settled(reader, detect(picture)) == '    ?    '


FLAT = Layout.load(learned=False)


def _calibration(camera):
    """Pixels of view(), 100 per square, are 1.1 mm each in the arm's frame; the table is at z 0."""
    from unbeatabot.markers import Calibration
    scale = np.diag([FLAT.square_size / 100, FLAT.square_size / 100, 1.0])
    return Calibration([(0.0, scale)], camera)


def _token(calibration, marker_id, square=None, at=None):
    """A token's marker as the calibrated camera sees it: on its top, 3 cm up."""
    x, y = at if at is not None else (np.array(square_centre(square, 100.0)) * FLAT.square_size / 100)
    return marker(marker_id, calibration.to_pixel(x, y, FLAT.height_of(FLAT.shape_of(marker_id))))


def test_a_raised_marker_seen_at_an_angle_is_put_on_its_own_square():
    calibration = _calibration((0.165, 0.60, 0.20))         # low, beyond row 3: square 8's top looks near 5
    seen = view(hidden=[5, 8])
    seen[FLAT.x_ids[0]] = _token(calibration, FLAT.x_ids[0], 8)
    seen[FLAT.o_ids[0]] = _token(calibration, FLAT.o_ids[0], 5)
    corrected, plain = BoardReader(FLAT, calibration=calibration), BoardReader(FLAT)
    for reader in (corrected, plain):
        settled(reader, view())                     # as in a game: the board starts empty
    assert settled(corrected, seen, 1.0) == '    O  X '
    assert settled(plain, seen, 1.0) == '    X  ? '         # uncorrected: the X is read on square 5


def test_spare_pieces_off_the_board_are_reported_in_the_arms_frame():
    calibration = _calibration((0.165, 0.60, 0.30))
    seen = view(hidden=[5])
    seen[FLAT.x_ids[0]] = _token(calibration, FLAT.x_ids[0], 5)                     # on the board
    seen[FLAT.o_ids[0]] = _token(calibration, FLAT.o_ids[0], at=(0.50, 0.10))      # beside it
    spares = BoardReader(FLAT, calibration=calibration).spares(seen)
    assert [(p['id'], p['shape']) for p in spares] == [(FLAT.o_ids[0], 'O')]
    assert spares[0]['x'] == pytest.approx(0.50, abs=0.001) and spares[0]['y'] == pytest.approx(0.10, abs=0.001)
    assert spares[0]['z'] == 0.0
    assert BoardReader(FLAT).spares(seen) == []                                    # no calibration, no spares
