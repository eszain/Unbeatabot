import math
import os

import pytest

from unbeatabot.board import load_yaml, square_centres

CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config')


def test_axis_aligned_board():
    # 3x3 grid of 10 cm squares, corner at (0.3, -0.15), rows run along +y, columns along +x
    c = square_centres((0.3, -0.15, 0.0), (0.3, 0.15, 0.0), (0.6, -0.15, 0.0), 0.10)
    assert c[1] == pytest.approx((0.35, -0.10, 0.0))
    assert c[3] == pytest.approx((0.35, 0.10, 0.0))
    assert c[5] == pytest.approx((0.45, 0.0, 0.0))
    assert c[9] == pytest.approx((0.55, 0.10, 0.0))


def test_rotated_tilted_board_keeps_spacing():
    a = (0.4, 0.0, 0.01)
    b = (0.4 + 0.3 * math.cos(0.5), 0.3 * math.sin(0.5), 0.02)
    c = (0.4 - 0.3 * math.sin(0.5), 0.3 * math.cos(0.5), 0.01)
    centres = square_centres(a, b, c, 0.10)
    assert math.dist(centres[1], centres[2]) == pytest.approx(0.10, abs=1e-3)
    assert math.dist(centres[1], centres[4]) == pytest.approx(0.10, abs=1e-3)
    assert centres[5][2] == pytest.approx(0.015, abs=1e-4)  # tilt follows the taught corners


def test_shipped_config_loads():
    cal = load_yaml(os.path.join(CONFIG, 'calibration.yaml'))
    centres = square_centres(cal['corner_1'], cal['corner_3'], cal['corner_7'], cal['square_size'])
    assert sorted(centres) == list(range(1, 10))
    assert len(cal['tray']) >= 4      # the robot plays O, so 4 tokens; playing X would need a 5th spot
    grasp = load_yaml(os.path.join(CONFIG, 'grasp.yaml'))
    assert {'approach_height', 'gripper_open', 'gripper_closed', 'X', 'O'} <= set(grasp)
