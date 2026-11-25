"""Teach the board corners and tray spots on the real arm, or measure the gripper.

    ros2 run unbeatabot teach              # board corners and tray spots
    ros2 run unbeatabot teach --gripper    # gripper values for config/grasp.yaml

Run it while the kinova_gen3 node (or fake_arm) is running. For each point, jog the
gripper there, pointing straight down with the closed fingertips on the mark, and
press Enter to record the tool position from /get_tool. Type s to keep the current
value, for example to re-teach only the board after it was bumped.

The result is written to config/calibration.yaml in the package's share directory,
which is the source file when the workspace is built with --symlink-install.

With --gripper it only moves the fingers, never the arm. It opens and closes the
gripper empty and on each token, waits for the fingers to stop (/set_gripper returns
while they are still moving), and prints the readings and suggested grasp.yaml values.
"""
import math
import os
import sys
import time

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


# (name in the results table of docs/arm_tests.md, /set_gripper value, what to put between the fingers)
GRIPPER_STEPS = [('fully open', 0.0, 'Keep the fingers empty.'),
                 ('fully closed', 1.0, 'Keep the fingers empty.'),
                 ('closed on an O', 1.0, 'Hold an O flat between the open fingers by its outer edge.'),
                 ('closed on an X', 1.0, 'Hold an X between the open fingers, notches facing the fingers.')]


def settle(read, clock=time.monotonic, sleep=time.sleep, still=0.002, hold=0.5, timeout=5.0):
    """Poll read() until it stays within `still` for `hold` seconds.

    Return (value, seconds from the call until the last movement), or (value, None) if
    it was still moving after `timeout` seconds, as foam can keep giving under the fingers.
    """
    start = clock()
    anchor, moved = read(), start
    while True:
        sleep(0.05)
        value, now = read(), clock()
        if abs(value - anchor) > still:
            anchor, moved = value, now
        elif now - moved >= hold:
            return value, round(moved - start, 2)
        if now - start >= timeout:
            return value, None


def measure_gripper(set_gripper, read_gripper, ask=input, wait=settle):
    """Run GRIPPER_STEPS and return {name: (reading, seconds to settle)}.

    The gripper is opened before every close, and left open at the end.
    """
    results = {}
    for name, value, setup in GRIPPER_STEPS:
        if value > 0:
            set_gripper(0.0)
            wait(read_gripper)
        ask(f'{setup} Press Enter to move the fingers to {value} ({name}): ')
        set_gripper(value)
        reading, seconds = results[name] = wait(read_gripper)
        print(f'  {name}: {reading:.3f}, ' +
              (f'stopped after {seconds} s' if seconds is not None else 'still moving after 5 s'))
    set_gripper(0.0)
    return results


def suggest_grasp(results, margin=0.1):
    """Return (grasp.yaml gripper values, warnings) from measure_gripper's results.

    gripper_open clears the wider token by `margin`, and gripper_closed squeezes the
    narrower one by `margin`. arm.py closes to gripper_closed, so an empty grasp stops
    there rather than at fully closed: missed_grasp is halfway between the narrower
    token and gripper_closed.
    """
    fully_open, fully_closed = results['fully open'][0], results['fully closed'][0]
    on_tokens = [results['closed on an O'][0], results['closed on an X'][0]]
    gripper_open = max(fully_open, min(on_tokens) - margin)
    gripper_closed = min(fully_closed, max(on_tokens) + margin)
    values = {'gripper_open': round(gripper_open, 3),
              'gripper_closed': round(gripper_closed, 3),
              'missed_grasp': round((max(on_tokens) + gripper_closed) / 2, 3)}
    warnings = []
    if gripper_closed - max(on_tokens) < margin / 2:
        warnings.append('a token reads almost fully closed, so a miss cannot be told apart: '
                        'check the token was really between the fingers')
    if min(on_tokens) - fully_open < margin / 2:
        warnings.append('a token reads almost fully open, so there is no room to approach it')
    return values, warnings


def gripper_table(results):
    """Rows for the Gripper table in docs/arm_tests.md."""
    rows = []
    for name, value, _ in GRIPPER_STEPS:
        reading, seconds = results[name]
        label = f'{name} (`{value}`)' if name.startswith('fully') else name
        rows.append(f'| {label} | {reading:.3f} | {"still moving" if seconds is None else seconds} | |')
    return '\n'.join(rows)


def main(args=None):
    # ROS is imported here so the functions above can be tested without it.
    import rclpy
    from rclpy.utilities import remove_ros_args

    rclpy.init(args=args)
    node = rclpy.create_node('teach')
    try:
        if '--gripper' in remove_ros_args(sys.argv if args is None else args)[1:]:
            _gripper_main(node)
        else:
            _teach_main(node)
    except (KeyboardInterrupt, EOFError):
        print('\nNot saved.')
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def _call(node, client, request):
    import rclpy
    future = client.call_async(request)
    rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
    if future.result() is None:
        raise RuntimeError(f'/{client.srv_name} did not answer')
    return future.result()


def _connect(node, srv, name):
    client = node.create_client(srv, name)
    if not client.wait_for_service(timeout_sec=5.0):
        print(f'No /{name} service. Start kinova_gen3_node (or fake_arm) first.')
        return None
    return client


def _teach_main(node):
    from ament_index_python.packages import get_package_share_directory
    from kinova_gen3_interfaces.srv import GetTool

    client = _connect(node, GetTool, 'get_tool')
    if client is None:
        return

    def read_position():
        tool = _call(node, client, GetTool.Request())
        return tool.x, tool.y, tool.z

    path = os.path.join(get_package_share_directory('unbeatabot'), 'config', 'calibration.yaml')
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


def _gripper_main(node):
    from kinova_gen3_interfaces.srv import GetGripper, SetGripper

    set_client, get_client = _connect(node, SetGripper, 'set_gripper'), _connect(node, GetGripper, 'get_gripper')
    if set_client is None or get_client is None:
        return
    print('Only the fingers move. Keep your own fingers clear of the jaws and a hand on the e-stop.')
    results = measure_gripper(
        lambda value: _call(node, set_client, SetGripper.Request(value=value)),
        lambda: _call(node, get_client, GetGripper.Request()).value)
    values, warnings = suggest_grasp(results)
    print('\nFor the Gripper table in docs/arm_tests.md:\n' + gripper_table(results))
    print('\nSuggested values for config/grasp.yaml (starting points, check them on a real pick):')
    for key, value in values.items():
        print(f'  {key}: {value}')
    for warning in warnings:
        print(f'WARNING: {warning}')
