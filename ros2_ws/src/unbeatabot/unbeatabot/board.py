"""Where the board squares are in the arm's base frame. Plain Python, no ROS.

The board is calibrated by touching three of its outer corners with the gripper
(see config/calibration.yaml): the corner next to square 1, the corner next to
square 3 and the corner next to square 7.
"""
import yaml


def _unit(v):
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v]


def square_centres(corner_1, corner_3, corner_7, square_size):
    """Return {square: (x, y, z)} for squares 1-9.

    Rows run from corner_1 towards corner_3, columns from corner_1 towards corner_7.
    """
    along_row = _unit([b - a for a, b in zip(corner_1, corner_3)])
    along_col = _unit([b - a for a, b in zip(corner_1, corner_7)])
    centres = {}
    for square in range(1, 10):
        row, col = divmod(square - 1, 3)
        u, v = (col + 0.5) * square_size, (row + 0.5) * square_size
        centres[square] = tuple(p + u * r + v * c for p, r, c in zip(corner_1, along_row, along_col))
    return centres


def load_yaml(path):
    with open(path) as f:
        return yaml.safe_load(f)
