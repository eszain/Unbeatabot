"""Marker reading on synthetic camera pictures: a board with corner and square markers and tokens
with markers on top, drawn on a table and seen at an angle, with blur, noise and JPEG."""
import math

import cv2
import numpy as np
import pytest

from unbeatabot.markers import (COVERED, EMPTY, Calibration, Layout, MarkerWatcher, detect, free_tokens, grip_yaws,
                                learn_board,
                                marker_image, read_board, square_targets)

LAYOUT = Layout.load(learned=False)     # the synthetic board is drawn from markers.yaml
PX_PER_MM = 3.0
TABLE_MM = (800, 600)
BOARD_AT_MM = (230, 140)       # where the grid's corner next to square 1 is on the table
BOARD_TURN = 12.0              # degrees the board is turned on the table
O_MM = 70           # the real tokens: a 70 mm disc and a 63 mm plus with 21 mm arms
X_MM, X_ARM_MM = 63, 21
FOAM = (35, 35, 35)

# The camera: table pixels to picture pixels, looking down at an angle.
TABLE_CORNERS = np.float32([[0, 0], [2400, 0], [2400, 1800], [0, 1800]])
VIEW_CORNERS = np.float32([[225, 60], [1695, 90], [1890, 1050], [30, 1035]])   # a 1080p camera
CAMERA = cv2.getPerspectiveTransform(TABLE_CORNERS, VIEW_CORNERS)


def table_to_arm(mm):
    """The arm's base frame, turned 90 degrees from the table picture: x away from the arm."""
    return (0.10 + mm[1] / 1000.0, 0.40 - mm[0] / 1000.0)


def board_to_table(u, v):
    """Board coordinates (metres) to table millimetres."""
    a = math.radians(BOARD_TURN)
    du, dv = u * 1000, v * 1000
    return (BOARD_AT_MM[0] + du * math.cos(a) - dv * math.sin(a), BOARD_AT_MM[1] + du * math.sin(a) + dv * math.cos(a))


def paste_marker(canvas, marker_id, centre_mm, size_mm, angle):
    """Draw a marker with its white margin, centred at centre_mm and turned by angle degrees."""
    side = int(size_mm * PX_PER_MM)
    pad = side // 6
    patch = np.full((side + 2 * pad, side + 2 * pad), 255, np.uint8)
    patch[pad:pad + side, pad:pad + side] = marker_image(marker_id, side)
    half = patch.shape[0] / 2
    a = math.radians(angle)
    rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    centre = np.array(centre_mm) * PX_PER_MM
    affine = np.hstack([rot, (centre - rot @ [half, half]).reshape(2, 1)])
    size = (canvas.shape[1], canvas.shape[0])
    warped = cv2.warpAffine(patch, affine, size, flags=cv2.INTER_LINEAR, borderValue=0)
    mask = cv2.warpAffine(np.full_like(patch, 255), affine, size, flags=cv2.INTER_NEAREST, borderValue=0)
    canvas[mask > 0] = warped[mask > 0][:, None]


def scene(tokens, hidden=(), held=None, tray=()):
    """A camera picture. tokens: {square: (marker id, angle)} on the board. held: same, but the
    token is over the square and its square marker still shows. tray: [(marker id, table mm, angle)]."""
    w, h = int(TABLE_MM[0] * PX_PER_MM), int(TABLE_MM[1] * PX_PER_MM)
    table = np.full((h, w, 3), (120, 135, 140), np.uint8)
    s = LAYOUT.square_size
    lo, hi = -0.07, 3 * s + 0.07
    paper = [board_to_table(u, v) for u, v in [(lo, lo), (hi, lo), (hi, hi), (lo, hi)]]
    cv2.fillPoly(table, [np.int32(np.array(paper) * PX_PER_MM)], (225, 228, 230))
    for k in range(4):
        for a, b in [((k * s, 0), (k * s, 3 * s)), ((0, k * s), (3 * s, k * s))]:
            cv2.line(table, np.int32(np.array(board_to_table(*a)) * PX_PER_MM),
                     np.int32(np.array(board_to_table(*b)) * PX_PER_MM), (50, 50, 50), 3)
    for marker_id, (u, v) in LAYOUT.fixed_points().items():
        if marker_id in hidden:
            continue
        size = LAYOUT.print_mm['corner' if marker_id in LAYOUT.corner_ids else 'square']
        paste_marker(table, marker_id, board_to_table(u, v), size, BOARD_TURN)
    placed = [(i, board_to_table(*square_centre(sq)), a, False) for sq, (i, a) in tokens.items()]
    placed += [(i, board_to_table(*square_centre(sq)), a, True) for sq, (i, a) in (held or {}).items()]
    placed += [(i, mm, a, False) for i, mm, a in tray]
    for marker_id, mm, angle, is_held in placed:
        shape = LAYOUT.shape_of(marker_id)
        if is_held:         # held a little to the side: its square's marker is still in view
            mm = (mm[0] + 40, mm[1] + 40)
        elif shape == 'O':
            cv2.circle(table, np.int32(np.array(mm) * PX_PER_MM), int(O_MM / 2 * PX_PER_MM), FOAM, -1)
        else:               # a plus, its arms along the marker's edges
            for arm in (0, 90):
                box = ((mm[0] * PX_PER_MM, mm[1] * PX_PER_MM), (X_MM * PX_PER_MM, X_ARM_MM * PX_PER_MM), angle + arm)
                cv2.fillPoly(table, [np.int32(cv2.boxPoints(box))], FOAM)
        paste_marker(table, marker_id, mm, LAYOUT.print_mm[f'{shape.lower()}_token'], angle)
    picture = cv2.warpPerspective(table, CAMERA, (1920, 1080), borderValue=(90, 90, 90))
    picture = cv2.GaussianBlur(picture, (3, 3), 0)
    noise = np.random.default_rng(len(tokens)).normal(0, 3, picture.shape)
    picture = np.clip(picture + noise, 0, 255).astype(np.uint8)
    return cv2.imdecode(cv2.imencode('.jpg', picture, [cv2.IMWRITE_JPEG_QUALITY, 85])[1], cv2.IMREAD_COLOR)


def square_centre(square):
    row, col = divmod(square - 1, 3)
    return ((col + 0.5) * LAYOUT.square_size, (row + 0.5) * LAYOUT.square_size)


def to_picture(mm):
    p = CAMERA @ np.array([mm[0] * PX_PER_MM, mm[1] * PX_PER_MM, 1.0])
    return p[:2] / p[2]


def calibration():
    """Fitted the way it is on the real arm: four markers' picture positions against touched arm positions."""
    seen = detect(scene({}))
    pairs = [(seen[i].centre, table_to_arm(board_to_table(*LAYOUT.fixed_points()[i]))) for i in LAYOUT.corner_ids]
    return Calibration.fit((0.0, pairs))


def test_the_layout_ids_are_distinct_and_in_the_dictionary():
    ids = [*LAYOUT.corner_ids, *LAYOUT.square_ids, *LAYOUT.x_ids, *LAYOUT.o_ids]
    assert len(ids) == len(set(ids)) and max(ids) < 50
    assert len(LAYOUT.corner_ids) == 4 and len(LAYOUT.square_ids) == 9
    assert len(LAYOUT.x_ids) >= 5 and len(LAYOUT.o_ids) >= 5


def test_every_board_marker_is_found_in_an_angled_picture():
    seen = detect(scene({}))
    assert set(LAYOUT.fixed_points()) <= set(seen)


def test_the_board_is_read_square_by_square():
    tokens = {1: (30, 0), 5: (20, 30), 9: (21, -70), 3: (31, 15)}
    assert read_board(detect(scene(tokens)), LAYOUT) == 'O O X   X'


def test_a_token_held_over_a_square_is_not_on_it_yet():
    board = read_board(detect(scene({5: (20, 0)}, held={1: (21, 0)})), LAYOUT)
    assert board == EMPTY * 4 + 'X' + EMPTY * 4


def test_the_board_is_still_found_with_corners_covered():
    board = read_board(detect(scene({5: (20, 0)}, hidden=(0, 1, 2))), LAYOUT)
    assert board == EMPTY * 4 + 'X' + EMPTY * 4


def test_a_hidden_square_without_a_token_is_covered_not_empty():
    board = read_board(detect(scene({5: (20, 0)}, hidden=(17,))), LAYOUT)     # a hand over square 8
    assert board == EMPTY * 4 + 'X' + EMPTY * 2 + COVERED + EMPTY


def test_no_board_in_the_picture():
    blank = np.full((1080, 1920, 3), 130, np.uint8)
    assert read_board(detect(blank), LAYOUT) is None


def test_the_squares_come_out_where_they_are_in_the_arm_frame():
    targets = square_targets(detect(scene({})), LAYOUT, calibration())
    for square, (x, y, z) in targets.items():
        tx, ty = table_to_arm(board_to_table(*square_centre(square)))
        assert math.hypot(x - tx, y - ty) < 0.003, square
        assert z == 0.0


@pytest.mark.parametrize('angle', [0, 17, 38, 61, -25])
def test_a_tray_token_is_found_with_its_turn(angle):
    flat = Layout(**{**LAYOUT.__dict__, 'x_height': 0.0, 'o_height': 0.0})    # the drawn tokens have no height
    spot = (700, 150)
    seen = detect(scene({}, tray=[(22, spot, angle), (33, (700, 260), 0)]))
    found = free_tokens(seen, flat, calibration(), 'X')
    assert [i for i, _ in found] == [22]
    x, y, _, turn = found[0][1]
    tx, ty = table_to_arm(spot)
    assert math.hypot(x - tx, y - ty) < 0.003
    a = math.radians(angle)
    ax, ay = table_to_arm((spot[0] + math.cos(a), spot[1] + math.sin(a)))
    want = math.degrees(math.atan2(ay - ty, ax - tx))
    assert abs((turn - want + 180) % 360 - 180) < 3.0


def test_tokens_on_the_board_are_not_free():
    seen = detect(scene({5: (20, 0)}, tray=[(21, (700, 150), 0)]))
    assert [i for i, _ in free_tokens(seen, LAYOUT, calibration(), 'X')] == [21]


def test_grip_yaws_are_a_quarter_turn_apart_and_in_range():
    yaws = grip_yaws(170.0, LAYOUT)
    assert len(yaws) == 4 and all(-180 < y <= 180 for y in yaws)
    assert sorted(round((y - yaws[0]) % 360) for y in yaws) == [0, 90, 180, 270]


def test_two_heights_place_a_point_at_any_height_exactly():
    # A pinhole camera above the table, looking down and a little sideways.
    k = np.array([[900, 0, 640], [0, 900, 360], [0, 0, 1.0]])
    a = math.radians(160)
    r = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    centre = np.array([0.35, 0.05, 0.9])
    camera = k @ np.hstack([r, (-r @ centre).reshape(3, 1)])

    def project(p):
        q = camera @ np.append(p, 1.0)
        return q[:2] / q[2]

    spots = [(0.2, -0.2), (0.5, -0.2), (0.5, 0.25), (0.2, 0.25), (0.35, 0.0)]
    planes = [(z, [(project([x, y, z]), (x, y)) for x, y in spots]) for z in (0.0, 0.05)]
    both, table_only = Calibration.fit(*planes), Calibration.fit(planes[0])
    point = np.array([0.45, 0.18, 0.02])
    x, y, _ = both.to_arm(project(point), 0.02)
    assert math.hypot(x - point[0], y - point[1]) < 1e-6
    x, y, _ = table_only.to_arm(project(point), 0.02)
    assert math.hypot(x - point[0], y - point[1]) > 0.002      # why the second height is worth teaching


def test_a_calibration_survives_saving(tmp_path):
    cal = calibration()
    cal.save(tmp_path / 'cal.yaml')
    again = Calibration.load(tmp_path / 'cal.yaml')
    assert np.allclose(again.to_arm((960, 540), 0.0), cal.to_arm((960, 540), 0.0))


def test_the_watcher_reports_only_the_players_settled_move():
    watch = MarkerWatcher(player='X', still=1.0, layout=LAYOUT)
    empty = scene({})
    one = scene({5: (20, 0)})
    robot = scene({5: (20, 0), 1: (30, 0)})
    hand = scene({1: (30, 0)})                                 # the X's marker covered by a hand
    two = scene({5: (20, 0), 1: (30, 0), 9: (21, 0)})
    covered = scene({5: (20, 0), 1: (30, 0)}, hidden=(18,))    # a hand over square 9 first
    moves = [watch.update(frame, t) for frame, t in [
        (empty, 0.0), (empty, 1.5),
        (one, 2.0), (one, 2.5), (one, 3.1),
        (robot, 4.0), (robot, 5.1),
        (hand, 6.0), (hand, 7.1),
        (covered, 7.5), (covered, 8.6),
        (two, 9.0), (two, 10.1),
    ]]
    assert [m for m in moves if m is not None] == [5, 9]


def test_the_board_is_learned_from_the_square_markers_alone():
    board = learn_board(detect(scene({})), LAYOUT)
    s, o = LAYOUT.square_size, LAYOUT.corner_offset
    for marker_id, (u, v) in LAYOUT.fixed_points().items():          # in squares, nothing measured
        assert math.hypot(board.points[marker_id][0] - u / s, board.points[marker_id][1] - v / s) < 0.02, marker_id
    assert max(board.off_centre.values()) < 0.02
    assert board.points[LAYOUT.corner_ids[0]][0] == pytest.approx(-o / s, abs=0.02)


def test_too_few_square_markers_to_learn_from():
    seen = detect(scene({}, hidden=LAYOUT.square_ids[:4]))
    assert learn_board(seen, LAYOUT) is None


def test_a_learned_board_reads_like_the_measured_one():
    board = learn_board(detect(scene({})), LAYOUT)
    s = LAYOUT.square_size
    learned = LAYOUT.with_board({'square_size': s, 'points': {i: (u * s, v * s) for i, (u, v) in board.points.items()},
                                 'x_height': 0.025})
    assert learned.x_height == 0.025 and learned.o_height == LAYOUT.o_height
    tokens = {1: (30, 0), 5: (20, 30), 9: (21, -70)}
    assert read_board(detect(scene(tokens)), learned) == read_board(detect(scene(tokens)), LAYOUT) == 'O   X   X'


def pinhole(centre, target=(0.35, 0.0, 0.0), focal=900.0):
    """project(point) -> pixel for a camera at `centre` looking at `target`: an angled tripod view."""
    centre, target = np.array(centre, float), np.array(target, float)
    forward = (target - centre) / np.linalg.norm(target - centre)
    right = np.cross(forward, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    r = np.array([right, down, forward])
    k = np.array([[focal, 0, 640], [0, focal, 360], [0, 0, 1.0]])
    camera = k @ np.hstack([r, (-r @ centre).reshape(3, 1)])

    def project(p):
        q = camera @ np.append(np.asarray(p, float), 1.0)
        return q[:2] / q[2]
    return project


ACROSS_THE_BOARD = (0.95, 0.05, 0.40)      # the tripod: across the board from the arm, low and angled
TABLE_SPOTS = [(0.20, -0.17), (0.20, 0.17), (0.45, 0.15), (0.45, -0.15), (0.33, 0.0)]
PIECE_TOPS = [(0.18, -0.26, 0.03), (0.42, -0.26, 0.03), (0.30, 0.27, 0.03)]


def angled_calibration(tops=PIECE_TOPS, camera=None):
    project = pinhole(ACROSS_THE_BOARD)
    points = [(project((x, y, -0.02)), (x, y, -0.02)) for x, y in TABLE_SPOTS]
    points += [(project((x, y, z - 0.02)), (x, y, z - 0.02)) for x, y, z in tops]
    return Calibration.fit_points(points, camera=camera), project


def test_touched_piece_tops_find_the_camera_and_fix_raised_markers():
    calibration, project = angled_calibration()
    assert calibration.table_z == pytest.approx(-0.02)
    assert np.linalg.norm(calibration.camera - ACROSS_THE_BOARD) < 0.01
    top = (0.38, 0.09, 0.01)                                  # a 3 cm piece top somewhere else
    x, y, _ = calibration.to_arm(project(top), top[2])
    assert math.hypot(x - top[0], y - top[1]) < 0.001
    flat = Calibration(calibration.planes).to_arm(project(top), top[2])
    assert math.hypot(flat[0] - top[0], flat[1] - top[1]) > 0.02       # what an angled camera does without it


def test_drop_finds_the_pixel_under_a_raised_marker():
    calibration, project = angled_calibration()
    below = calibration.drop(project((0.30, -0.05, 0.01)), 0.03)
    assert np.allclose(below, project((0.30, -0.05, -0.02)), atol=0.5)
    assert np.allclose(calibration.to_pixel(0.30, -0.05, 0.01), project((0.30, -0.05, 0.01)), atol=0.5)


def test_a_rough_camera_position_still_fixes_most_of_the_error():
    rough = np.array(ACROSS_THE_BOARD) + (0.05, -0.04, 0.05)
    calibration, project = angled_calibration(tops=(), camera=rough)
    top = (0.38, 0.09, 0.01)
    x, y, _ = calibration.to_arm(project(top), top[2])
    assert math.hypot(x - top[0], y - top[1]) < 0.003


def test_without_piece_tops_or_a_camera_nothing_is_corrected():
    calibration, _ = angled_calibration(tops=())
    assert calibration.camera is None and not calibration.corrects_height()


def test_the_camera_position_survives_saving(tmp_path):
    calibration, project = angled_calibration()
    calibration.save(tmp_path / 'cal.yaml')
    again = Calibration.load(tmp_path / 'cal.yaml')
    assert again.corrects_height()
    pixel = project((0.3, 0.1, 0.01))
    assert np.allclose(again.to_arm(pixel, 0.01), calibration.to_arm(pixel, 0.01), atol=1e-4)
