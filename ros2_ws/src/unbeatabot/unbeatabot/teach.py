"""Teach the board corners and tray spots on the real arm.

    ros2 run unbeatabot teach

Run it while the kinova_gen3 node (or fake_arm) is running. For each point, jog the
gripper there, pointing straight down with the closed fingertips on the mark, and
press Enter to record the tool position from /get_tool. Type s to keep the current
value, for example to re-teach only the board after it was bumped.

The result is written to config/calibration.yaml in the package's share directory,
which is the source file when the workspace is built with --symlink-install.
"""
import math
import os

import yaml

from unbeatabot.board import load_yaml

CORNERS = [('corner_1', 'the outer board corner next to square 1'),
           ('corner_3', 'the outer board corner next to square 3'),
           ('corner_7', 'the outer board corner next to square 7')]

HEADER = """\
# Board and tray positions in the arm's base frame (metres), as reported by /get_tool.
# Written by `ros2 run unbeatabot teach`. corner_1, corner_3 and corner_7 are the outer
# board corners next to squares 1, 3 and 7. Tray spots are used in order.
"""


def teach(cal, read_position, ask=input):
    """Return a copy of `cal` with the square size, corners and tray spots taught.

    read_position() returns the tool's current (x, y, z); ask(prompt) returns what the user typed.
    """
    cal = dict(cal, square_size=_ask_size(cal['square_size'], ask))
    for key, where in CORNERS:
        cal[key] = _record(where, cal[key], read_position, ask)
    cal['tray'] = [_record(f'tray spot {i + 1}', old, read_position, ask)
                   for i, old in enumerate(cal['tray'])]
    return cal


def _ask_size(old, ask):
    while True:
        answer = ask(f'Side of one board square in metres, measured with a ruler [{old}]: ').strip()
        if not answer:
            return old
        try:
            size = float(answer)
        except ValueError:
            size = 0.0
        if 0.02 <= size <= 0.25:  # a 3x3 board of these still fits in the arm's 0.76 m reach
            return size
        print('  Enter the size in metres, for example 0.1 for 10 cm.')


def _record(where, old, read_position, ask):
    if ask(f'Put the fingertips on {where} and press Enter (s keeps {old}): ').strip().lower() == 's':
        return old
    position = [round(v, 4) for v in read_position()]
    print(f'  recorded {position}')
    return position


def check(cal, tolerance=0.01):
    """Return warnings when the taught corners do not match the measured square size."""
    c1, side = cal['corner_1'], 3 * cal['square_size']
    warnings = []
    for key in ('corner_3', 'corner_7'):
        length = math.dist(c1, cal[key])
        if abs(length - side) > tolerance:
            warnings.append(f'corner_1 to {key} is {length:.3f} m, but 3 squares are {side:.3f} m')
    row = [b - a for a, b in zip(c1, cal['corner_3'])]
    col = [b - a for a, b in zip(c1, cal['corner_7'])]
    lengths = math.hypot(*row) * math.hypot(*col)
    if lengths:
        cos = max(-1.0, min(1.0, sum(r * c for r, c in zip(row, col)) / lengths))
        angle = math.degrees(math.acos(cos))
        if abs(angle - 90) > 3:
            warnings.append(f'the board edges meet at {angle:.0f} degrees instead of 90')
    return warnings


def save(cal, path):
    with open(path, 'w') as f:
        f.write(HEADER)
        yaml.safe_dump(cal, f, default_flow_style=None, sort_keys=False)


def main(args=None):
    # ROS is imported here so the functions above can be tested without it.
    import rclpy
    from ament_index_python.packages import get_package_share_directory
    from kinova_gen3_interfaces.srv import GetTool

    rclpy.init(args=args)
    node = rclpy.create_node('teach')
    client = node.create_client(GetTool, 'get_tool')

    def read_position():
        future = client.call_async(GetTool.Request())
        rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
        if future.result() is None:
            raise RuntimeError('/get_tool did not answer')
        tool = future.result()
        return tool.x, tool.y, tool.z

    path = os.path.join(get_package_share_directory('unbeatabot'), 'config', 'calibration.yaml')
    try:
        if not client.wait_for_service(timeout_sec=5.0):
            print('No /get_tool service. Start kinova_gen3_node (or fake_arm) first.')
            return
        cal = teach(load_yaml(path), read_position)
        warnings = check(cal)
        for warning in warnings:
            print(f'WARNING: {warning}')
        if warnings and input('Save anyway? [y/N] ').strip().lower() != 'y':
            print('Not saved.')
            return
        save(cal, path)
        print(f'Saved {os.path.realpath(path)}')
        if not os.path.islink(path):
            print('This is the installed copy, so the next colcon build will overwrite it. '
                  'Copy it to the source config/ folder, or build with --symlink-install.')
    except (KeyboardInterrupt, EOFError):
        print('\nNot saved.')
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
