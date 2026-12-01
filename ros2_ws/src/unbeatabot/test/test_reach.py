"""The board and tray must be somewhere the arm can point straight down.

docs/reach_pointing_down.csv is the arm's own answer on a 5 cm grid at six tool heights
(tools/check_wrist_model.py). A position counts as reachable only if every grid point around
it is, at the heights above and below, so the check errs on the safe side.
"""
import csv
import os

from unbeatabot.board import load_yaml, square_centres

HERE = os.path.dirname(__file__)
REACH_CSV = os.path.join(HERE, '..', '..', '..', '..', 'docs', 'reach_pointing_down.csv')
CONFIG = os.path.join(HERE, '..', 'config')


# Taught spots confirmed by the arm's IK or real-arm moves where the 5 cm grid is too coarse (2026-11-30).
IK_CHECKED = {
    (0.42, -0.26, 0.0),
    (0.42, -0.26, 0.06),
    (0.42, -0.26, 0.078),
    (0.461, -0.105, 0.078),
    (0.459, 0.118, 0.078),
}


def load_reach(path=REACH_CSV):
    """{(x, y, z): reachable} from the CSV, keyed by the grid values rounded to the millimetre."""
    with open(path) as f:
        return {(round(float(r['x']), 3), round(float(r['y']), 3), round(float(r['z']), 3)): r['reachable'] == '1'
                for r in csv.DictReader(f)}


def in_reach(reach, x, y, z):
    """True if the tool can point down at (x, y, z), judged from the grid points around it."""
    xs, ys, zs = (sorted({key[i] for key in reach}) for i in range(3))
    if not (xs[0] <= x <= xs[-1] and ys[0] <= y <= ys[-1] and zs[0] <= z <= zs[-1]):
        return False

    def around(values, v):
        below = max(g for g in values if g <= v + 1e-9)
        above = min(g for g in values if g >= v - 1e-9)
        return {below, above}

    return all(reach[(gx, gy, gz)] for gx in around(xs, x) for gy in around(ys, y) for gz in around(zs, z))


def test_in_reach_is_conservative_and_stays_inside_the_grid():
    reach = load_reach()
    assert len(reach) == 780 and any(reach.values()) and not all(reach.values())
    assert in_reach(reach, 0.30, 0.0, 0.0)             # well inside
    assert not in_reach(reach, 0.60, 0.0, 0.0)         # past the grid
    assert not in_reach(reach, 0.55, 0.0, 0.0)         # the grid edge is out of reach
    assert not in_reach(reach, 0.30, 0.0, 0.5)         # higher than the grid
    # a point between grid points needs all of them: x 0.525 sits between 0.50 and 0.55
    assert not in_reach(reach, 0.525, 0.0, 0.0)


def test_board_and_tray_are_somewhere_the_arm_can_point_down():
    cal = load_yaml(os.path.join(CONFIG, 'calibration.yaml'))
    grasp = load_yaml(os.path.join(CONFIG, 'grasp.yaml'))
    reach = load_reach()
    centres = square_centres(cal['corner_1'], cal['corner_3'], cal['corner_7'], cal['square_size'])
    places = [(f'square {n}', *c) for n, c in centres.items()] + \
             [(f'tray spot {i + 1}', *spot) for i, spot in enumerate(cal['tray'])]
    lowest = min(grasp[shape]['grasp_height'] for shape in ('X', 'O'))
    for name, x, y, z in places:
        # z is the table; the tool goes down to the grasp height above it and comes in from the approach height
        for height in (z + lowest, z + grasp['approach_height']):
            assert (round(x, 3), round(y, 3), round(height, 3)) in IK_CHECKED or in_reach(reach, x, y, height), \
                f'{name} at ({x:.3f}, {y:.3f}, {height:.3f}) is outside the area the arm can point down in'
