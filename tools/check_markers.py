"""Check that the markers can be read, and that the arm can get to them.

Run it from the repository root. The camera step needs only OpenCV. The other steps talk to the arm,
so source the workspace first and have the arm driver (or fake_arm) running.

    python3 tools/check_markers.py camera        # live view: which markers are read, and how often
    python3 tools/check_markers.py calibrate     # touch 4 or more markers with the gripper: camera -> arm
    python3 tools/check_markers.py reach         # where each marker is for the arm, and can it get there (no motion)
    python3 tools/check_markers.py move          # move the arm above each marker in turn, asking first (MOVES THE ARM)

Options: --camera 0 (a device number or a stream URL), --image photo.jpg (camera and reach only),
--calibration PATH, --hover 0.10 (metres above a marker for move), --no-window, --seconds 10.
"""
import argparse
import csv
import math
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PKG = os.path.join(ROOT, 'ros2_ws', 'src', 'unbeatabot')
sys.path.insert(0, PKG)
from unbeatabot.markers import (Calibration, Layout, Marker, detect, grip_yaws,  # noqa: E402
                                read_board, square_targets, token_pose)
from unbeatabot.wrist import choose_yaw  # noqa: E402

DEFAULT_CALIBRATION = os.path.join(PKG, 'config', 'marker_calibration.yaml')
REACH_CSV = os.path.join(ROOT, 'docs', 'reach_pointing_down.csv')
GOOD = 0.9                  # a marker read in at least this share of frames counts as reliable
ANY_YAW = [0.0, 90.0, 180.0, -90.0]
MIN_HOVER = 0.05            # metres: move never goes lower than this above a marker


# ---------------------------------------------------------------- camera

class Camera:
    """Frames from a camera, or the same photo over and over."""

    def __init__(self, source='0', image=None):
        self.photo = None
        if image:
            self.photo = cv2.imread(image)
            if self.photo is None:
                sys.exit(f'Cannot read the picture {image!r}.')
            return
        self.cap = cv2.VideoCapture(int(source) if str(source).isdigit() else str(source))
        if not self.cap.isOpened():
            sys.exit(f'Cannot open camera {source!r}. Try --camera 1, or a stream URL.')
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)       # the small X markers need the pixels
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        for _ in range(10):                                 # let exposure and focus settle
            self.cap.read()
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)             # a camera that keeps refocusing jitters

    def frame(self):
        if self.photo is not None:
            return self.photo.copy()
        ok, frame = self.cap.read()
        if not ok:
            sys.exit('The camera stopped sending pictures.')
        return frame


def look(camera, layout, frames=15):
    """{id: Marker} from several frames: each marker's corners are the median of the frames it was
    in, and a marker counts only if it was in at least half of them."""
    found = {}
    for _ in range(frames):
        for marker_id, marker in detect(camera.frame(), layout.dictionary).items():
            found.setdefault(marker_id, []).append(marker.corners)
    return {i: Marker(i, np.median(c, axis=0)) for i, c in found.items() if len(c) >= frames / 2}


def role(layout, marker_id):
    if marker_id in layout.corner_ids:
        return f'corner by square {(1, 3, 9, 7)[layout.corner_ids.index(marker_id)]}'
    if marker_id in layout.square_ids:
        return f'square {layout.square_ids.index(marker_id) + 1}'
    shape = layout.shape_of(marker_id)
    return f'{shape} piece' if shape else 'not one of ours'


def draw(frame, seen, layout, board):
    for marker_id, m in seen.items():
        colour = (0, 200, 0) if layout.shape_of(marker_id) is None else (255, 120, 0)
        cv2.polylines(frame, [m.corners.astype(np.int32)], True, colour, 3)
        x, y = m.centre.astype(int)
        cv2.putText(frame, str(marker_id), (x - 12, y + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
    rows = ['board not found'] if board is None else [board[k:k + 3].replace(' ', '.') for k in (0, 3, 6)]
    missing = [i for i in layout.corner_ids if i not in seen]
    if missing:
        rows.append('corners missing: ' + ' '.join(map(str, missing)))
    rows.append('q to stop')
    for k, text in enumerate(rows):
        cv2.putText(frame, text, (20, 50 + 45 * k), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 0), 6)
        cv2.putText(frame, text, (20, 50 + 45 * k), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255, 255, 255), 2)


def check_camera(args, layout):
    """Read markers frame after frame and report how reliably each one is seen."""
    camera = Camera(args.camera, args.image)
    seconds = args.seconds or (10 if args.no_window else None)
    counts, frames, start = {}, 0, time.monotonic()
    while True:
        frame = camera.frame()
        seen = detect(frame, layout.dictionary)
        frames += 1
        for marker_id in seen:
            counts[marker_id] = counts.get(marker_id, 0) + 1
        if not args.no_window:
            draw(frame, seen, layout, read_board(seen, layout))
            shown = cv2.resize(frame, None, fx=0.6, fy=0.6) if frame.shape[1] > 1400 else frame
            cv2.imshow('markers (q to stop)', shown)
            if cv2.waitKey(0 if args.image else 1) & 0xFF in (ord('q'), 27):
                break
        if args.image or (seconds and time.monotonic() - start > seconds):
            break
    # Headless OpenCV builds do not implement HighGUI cleanup either.  In
    # report-only mode no window was created, so avoid calling it at all.
    if not args.no_window:
        cv2.destroyAllWindows()

    print(f'\n{frames} frame(s). A marker is reliable if it was read in at least {GOOD:.0%} of them.\n')
    print(f'{"ID":>4}  {"what":<20} {"read":>6}  result')
    board_ids = list(layout.corner_ids) + list(layout.square_ids)
    weak_corners = []
    for marker_id in sorted(set(counts) | set(board_ids)):
        share = counts.get(marker_id, 0) / frames
        if share >= GOOD:
            result = 'OK'
        elif share > 0:
            result = 'WEAK: check glare, focus, flatness and the white border'
        elif marker_id in layout.square_ids:
            result = 'not seen (fine if a piece is on that square)'
        else:
            result = 'NOT SEEN'
        if marker_id in layout.corner_ids and share < GOOD:
            weak_corners.append(marker_id)
        print(f'{marker_id:>4}  {role(layout, marker_id):<20} {share:>6.0%}  {result}')
    if weak_corners:
        print(f'\nCorner markers {weak_corners} are not reliable. The board can still be found from the squares,'
              ' but not once pieces cover them.')
    return 1 if weak_corners else 0


# ---------------------------------------------------------------- arm and reach

def connect_arm():
    try:
        import rclpy
        from unbeatabot.arm import Arm
    except ImportError as e:
        sys.exit(f'Cannot talk to the arm ({e}). Source the workspace first: source ros2_ws/install/setup.bash')
    rclpy.init()
    return Arm()


def load_reach(path=REACH_CSV):
    """{(x, y, z): reachable} from the arm's own reach map (docs/reach_pointing_down.csv)."""
    with open(path) as f:
        return {(round(float(r['x']), 3), round(float(r['y']), 3), round(float(r['z']), 3)): r['reachable'] == '1'
                for r in csv.DictReader(f)}


def in_reach(reach, x, y, z):
    """True if the tool can point straight down at (x, y, z): every map point around it must be reachable.
    The same check as test/test_reach.py."""
    xs, ys, zs = (sorted({key[i] for key in reach}) for i in range(3))
    if not (xs[0] <= x <= xs[-1] and ys[0] <= y <= ys[-1] and zs[0] <= z <= zs[-1]):
        return False

    def around(values, v):
        return {max(g for g in values if g <= v + 1e-9), min(g for g in values if g >= v - 1e-9)}

    return all(reach[(gx, gy, gz)] for gx in around(xs, x) for gy in around(ys, y) for gz in around(zs, z))


def load_calibration(path):
    if not os.path.exists(path):
        sys.exit(f'No calibration at {path}. Run: python3 tools/check_markers.py calibrate')
    calibration = Calibration.load(path)
    return calibration, calibration.planes[0][0]


def targets(seen, layout, calibration, table_z):
    """[(name, x, y, z, yaws)]: every square (even covered ones), every corner and piece in view.
    z is the marker's height (a piece's top), yaws are the tool turns that would do there."""
    out = []
    squares = square_targets(seen, layout, calibration, table_z)
    if squares is None:
        print('The board is not found, so the squares are left out.')
    else:
        for square, (x, y, z) in squares.items():
            out.append((f'square {square} (ID {layout.square_ids[square - 1]})', x, y, z, ANY_YAW))
    for marker_id in layout.corner_ids:
        if marker_id in seen:
            x, y, z = calibration.to_arm(seen[marker_id].centre, table_z)
            out.append((f'{role(layout, marker_id)} (ID {marker_id})', x, y, z, ANY_YAW))
    for marker_id in sorted(seen):
        shape = layout.shape_of(marker_id)
        if shape:
            x, y, z, angle = token_pose(seen[marker_id], calibration, layout, table_z)
            out.append((f'{shape} piece (ID {marker_id})', x, y, z + layout.height_of(shape), grip_yaws(angle, layout)))
    return out


def check_reach(args, layout):
    """Where each marker is for the arm, and whether the arm can point down there. Nothing moves."""
    calibration, table_z = load_calibration(args.calibration)
    seen = look(Camera(args.camera, args.image), layout)
    reach = load_reach()
    rows = targets(seen, layout, calibration, table_z)
    print(f'\nTable at z = {table_z:.3f} m. Checked at the marker and {args.hover * 100:.0f} cm above it.\n')
    print(f'{"target":<28} {"x":>7} {"y":>7} {"z":>7}  {"yaw":>5}  result')
    bad = 0
    for name, x, y, z, yaws in rows:
        yaw = choose_yaw(x, y, yaws)
        problems = []
        if not in_reach(reach, x, y, z):
            problems.append('cannot point down at it')
        if not in_reach(reach, x, y, z + args.hover):
            problems.append('cannot point down above it')
        if yaw is None:
            problems.append('no wrist turn fits')
        bad += bool(problems)
        shown = '  -  ' if yaw is None else f'{yaw:5.0f}'
        print(f'{name:<28} {x:7.3f} {y:7.3f} {z:7.3f}  {shown}  {"OK" if not problems else ", ".join(problems)}')
    print(f'\n{len(rows) - bad} of {len(rows)} reachable.')
    return 1 if bad else 0


# ---------------------------------------------------------------- calibrate

def calibrate(args, layout):
    """Touch board markers with the gripper to tie camera pixels to the arm's base frame."""
    camera = Camera(args.camera)
    print('Looking at the board. Keep the camera and the board still from now on.')
    seen = look(camera, layout, frames=30)
    ids = [i for i in list(layout.corner_ids) + list(layout.square_ids) if i in seen]
    if len(ids) < 4:
        sys.exit(f'Only {len(ids)} board markers in view; at least 4 are needed, best the 4 corners.')
    arm = connect_arm()
    print('\nFor each marker: jog the gripper (Kinova Web App or gamepad) until its tip touches the centre')
    print('of the marker, then press Enter to record /get_tool. s skips a marker, d finishes,')
    print('and typing "x y z" (metres) records that position instead of reading the arm.\n')
    pairs = []
    try:
        for marker_id in ids:
            answer = input(f'Marker {marker_id} ({role(layout, marker_id)}): ').strip().lower()
            if answer == 's':
                continue
            if answer == 'd':
                break
            xyz = [float(v) for v in answer.split()] if answer else arm._tool()[:3]
            if len(xyz) != 3:
                print('  Type three numbers, x y z, or just press Enter.')
                continue
            pairs.append((seen[marker_id].centre, xyz))
            print(f'  recorded ({xyz[0]:.3f}, {xyz[1]:.3f}, {xyz[2]:.3f})')
    finally:
        _shutdown()
    if len(pairs) < 4:
        sys.exit(f'Only {len(pairs)} markers recorded; at least 4 are needed. Nothing saved.')

    heights = [xyz[2] for _, xyz in pairs]
    table_z = sum(heights) / len(heights)
    calibration = Calibration.fit((table_z, [(pixel, xyz[:2]) for pixel, xyz in pairs]))
    spread = 1000 * (max(heights) - min(heights))
    print(f'\nTable at z = {table_z:.3f} m; the touched points differ by up to {spread:.0f} mm in height'
          ' (more than 10 mm: the table is tilted or a touch was off).')
    if len(pairs) > 4:      # with spare points, see how well each one fits the rest
        worst = max(math.dist(calibration.to_arm(pixel, table_z)[:2], xyz[:2]) for pixel, xyz in pairs)
        print(f'Worst touched point is {worst * 1000:.1f} mm from where the camera puts it.')
    calibration.save(args.calibration)
    print(f'Saved {args.calibration}. Redo this if the camera or the arm moves.')
    return 0


# ---------------------------------------------------------------- move

def move(args, layout):
    """Move the arm above each marker in turn, asking before every move."""
    if args.hover < MIN_HOVER:
        sys.exit(f'--hover must be at least {MIN_HOVER} m, so the gripper never comes down onto the board.')
    calibration, table_z = load_calibration(args.calibration)
    seen = look(Camera(args.camera), layout)
    reach = load_reach()
    rows = targets(seen, layout, calibration, table_z)
    arm = connect_arm()
    print(f'\nTHIS MOVES THE ARM. It goes home first, then {args.hover * 100:.0f} cm above each marker.')
    print('Keep a hand on the e-stop and the space around the arm clear.')
    results = []
    try:
        if input('Type yes to start: ').strip().lower() != 'yes':
            return 0
        for name, x, y, z, yaws in rows:
            hover = z + args.hover
            yaw = choose_yaw(x, y, yaws)
            if yaw is None or not in_reach(reach, x, y, hover):
                results.append((name, 'skipped: out of reach'))
                continue
            answer = input(f'{name}: move above it to ({x:.3f}, {y:.3f}, {hover:.3f}), yaw {yaw:.0f}? '
                           '[Enter go / s skip / q stop] ').strip().lower()
            if answer == 'q':
                break
            if answer == 's':
                results.append((name, 'skipped'))
                continue
            if not arm._move(x, y, hover, yaw):
                tool = arm._tool()
                results.append((name, f'DID NOT ARRIVE: stopped at ({tool[0]:.3f}, {tool[1]:.3f}, {tool[2]:.3f})'))
                continue
            seen_ok = input('  Is the gripper centred over the marker? [y / n, or how far off in mm] ').strip()
            results.append((name, 'arrived' + ('' if not seen_ok else f', centred: {seen_ok}')))
        if input('Send the arm home? [Y/n] ').strip().lower() != 'n':
            arm._home()
    finally:
        _shutdown()
    print(f'\n{"target":<28} result')
    for name, result in results:
        print(f'{name:<28} {result}')
    return 1 if any('NOT' in r for _, r in results) else 0


def _shutdown():
    try:
        import rclpy
        if rclpy.ok():
            rclpy.shutdown()
    except ImportError:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('step', choices=['camera', 'calibrate', 'reach', 'move'])
    parser.add_argument('--camera', default='0', help='device number or stream URL (default 0)')
    parser.add_argument('--image', help='a photo instead of the camera (camera and reach only)')
    parser.add_argument('--calibration', default=DEFAULT_CALIBRATION, help='where the calibration is kept')
    parser.add_argument('--hover', type=float, default=0.10, help='metres above a marker (default 0.10)')
    parser.add_argument('--no-window', action='store_true', help='no live view; print the report only')
    parser.add_argument('--seconds', type=float, help='how long the camera step watches (default: until q)')
    args = parser.parse_args()
    layout = Layout.load()
    step = {'camera': check_camera, 'calibrate': calibrate, 'reach': check_reach, 'move': move}[args.step]
    sys.exit(step(args, layout))


if __name__ == '__main__':
    main()
