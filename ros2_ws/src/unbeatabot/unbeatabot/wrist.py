"""Which tool yaw the wrist can reach when the tool points straight down. Plain Python, no ROS.

Fitted and checked on the lab arm (docs/arm_tests.md, "Wrist model"). With the tool pointing
straight down at (x, y), the first joint and the wrist follow from the position alone:

    joint 1 = atan2(y, x) + asin(SHOULDER_OFFSET / hypot(x, y))
    joint 6 = 180 + joint 1 - yaw

where yaw is theta_z in the (180, 0, theta_z) form that /set_tool takes. The wrist cannot go
past about +-149 degrees. A yaw beyond that is not refused by the arm: it turns the wrist as far
as it can, stops short and still reports success, so check here first. Angles are degrees.
"""
import math

SHOULDER_OFFSET = 0.067     # metres: the arm's shoulder sits this far to the side of the base axis
WRIST_LIMIT = 148.98        # Gen3 Lite joint 6, either way


def _wrap(angle):
    return (angle + 180.0) % 360.0 - 180.0


def base_angle(x, y):
    """Joint 1 for a tool pointing down at (x, y), -180 to 180."""
    r = math.hypot(x, y)
    if r < SHOULDER_OFFSET:
        raise ValueError(f'({x}, {y}) is too close to the base axis for the tool to point down there')
    return _wrap(math.degrees(math.atan2(y, x) + math.asin(SHOULDER_OFFSET / r)))


def wrist_angle(x, y, yaw):
    """Joint 6 the wrist needs for the tool at (x, y) pointing down with this yaw, -180 to 180."""
    return _wrap(180.0 + base_angle(x, y) - yaw)


def reachable(x, y, yaw, margin=0.0):
    """True if the wrist can turn to this yaw with `margin` degrees to spare."""
    return abs(wrist_angle(x, y, yaw)) <= WRIST_LIMIT - margin


def choose_yaw(x, y, yaws, margin=5.0):
    """The yaw in `yaws` that needs the least wrist turn at (x, y), or None if none is reachable.

    For an X, pass its four equivalent angles, for example [45, 135, -135, -45]. The unreachable
    gap is about 60 degrees wide, so one of four angles 90 degrees apart is always reachable.
    """
    best = min(yaws, key=lambda yaw: abs(wrist_angle(x, y, yaw)))
    return best if reachable(x, y, best, margin) else None
