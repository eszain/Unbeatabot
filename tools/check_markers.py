"""Check that the markers can be read, and that the arm can get to them.

Run it from the repository root. The camera step needs only OpenCV. The other steps talk to the arm,
so source the workspace first and have the arm driver (or fake_arm) running.

    python3 tools/check_markers.py camera        # live view: which markers are read, and how often
    python3 tools/check_markers.py calibrate     # touch 4 or more markers with the gripper: camera -> arm
    python3 tools/check_markers.py reach         # where each marker is for the arm, and can it get there (no motion)
    python3 tools/check_markers.py move          # move the arm above each marker in turn, asking first (MOVES THE ARM)

With the camera and ROS on different systems, save what the camera sees, then use it where ROS is:
    python3 tools/check_markers.py calibrate --save-view view.yaml     # where the camera is
    python3 tools/check_markers.py calibrate --view view.yaml          # where ROS and the arm are
    python3 tools/check_markers.py move --view view.yaml               # also works for reach

Options: --camera 0 (a device number or a stream URL), --width 1280 --height 720 --focus 15 (-1: autofocus),
--image photo.jpg (camera, reach and calibrate),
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
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PKG = os.path.join(ROOT, 'ros2_ws', 'src', 'unbeatabot')
sys.path.insert(0, PKG)
from unbeatabot.markers import (Calibration, Layout, Marker, detect, grip_yaws, learn_board,  # noqa: E402
                                read_board, square_targets, token_pose)
from unbeatabot.wrist import choose_yaw  # noqa: E402

DEFAULT_CALIBRATION = os.path.join(PKG, 'config', 'marker_calibration.yaml')
REACH_CSV = os.path.join(ROOT, 'docs', 'reach_pointing_down.csv')
GOOD = 0.9                  # a marker read in at least this share of frames counts as reliable
ANY_YAW = [0.0, 90.0, 180.0, -90.0]
MIN_HOVER = 0.05            # metres: move never goes lower than this above a marker


# ---------------------------------------------------------------- camera

class Camera:
    """Frames from a camera, or the same photo over and over.

    A camera device is opened as MJPG (compressed): uncompressed frames can be too much for a laptop's
    USB port and come out black. The size and a fixed focus come from the options; the defaults suit
    the lab's LifeCam Studio (1280x720, focus 15; its autofocus hunts on the plain white board).
    """

    def __init__(self, source='0', image=None, width=1280, height=720, focus=15):
        self.photo = None
        if image:
            self.photo = cv2.imread(image)
            if self.photo is None:
                sys.exit(f'Cannot read the picture {image!r}.')
            return
        if not str(source).isdigit():
            self.cap = cv2.VideoCapture(str(source))
        else:
            self.cap = cv2.VideoCapture(int(source))
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            if focus >= 0:
                self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
                self.cap.set(cv2.CAP_PROP_FOCUS, focus)
        if not self.cap.isOpened():
            sys.exit(f'Cannot open camera {source!r}. Try --camera 1, or a stream URL.')
        for _ in range(10):                                 # let the exposure settle
            self.cap.read()
        frame = self.frame()
        print(f'Camera {source}: {frame.shape[1]}x{frame.shape[0]}')
        if frame.mean() < 3:
            print('  The picture is black. Try a smaller size (--width 640 --height 480), another USB port,'
                  ' or replug the camera.')

    @classmethod
    def from_args(cls, args, photo_allowed=True):
        image = args.image if photo_allowed else None
        return cls(args.camera, image, args.width, args.height, args.focus)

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
    camera = Camera.from_args(args)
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


def load_yaml_file(path):
    with open(path) as f:
        return yaml.safe_load(f)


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
    seen = load_view(args.view) if args.view else look(Camera.from_args(args), layout)
    reach = load_reach()
    rows = targets(seen, layout, calibration, table_z)
    # The gripper never goes lower than the grasp height above the table, and comes in from the approach
    # height, so check there (as test_reach.py does). The table itself errs too far on the safe side.
    grasp = load_yaml_file(os.path.join(PKG, 'config', 'grasp.yaml'))
    low = table_z + min(grasp[shape]['grasp_height'] for shape in ('X', 'O'))
    high = table_z + grasp['approach_height']
    print(f'\nTable at z = {table_z:.3f} m. Checked where the gripper works: z {low:.3f} (grasp) and '
          f'{high:.3f} (approach).\n')
    print(f'{"target":<28} {"x":>7} {"y":>7} {"z":>7}  {"yaw":>5}  result')
    bad = 0
    for name, x, y, z, yaws in rows:
        yaw = choose_yaw(x, y, yaws)
        problems = []
        if not in_reach(reach, x, y, low):
            problems.append('cannot reach down to grasp height')
        if not in_reach(reach, x, y, high):
            problems.append('cannot reach the approach height above it')
        if yaw is None:
            problems.append('no wrist turn fits')
        bad += bool(problems)
        shown = '  -  ' if yaw is None else f'{yaw:5.0f}'
        print(f'{name:<28} {x:7.3f} {y:7.3f} {z:7.3f}  {shown}  {"OK" if not problems else ", ".join(problems)}')
    print(f'\n{len(rows) - bad} of {len(rows)} reachable.')
    return 1 if bad else 0


# ---------------------------------------------------------------- calibrate

def calibrate(args, layout):
    """Learn the board from its markers and tie the camera to the arm, with nothing measured by hand.

    1. With the board empty, the camera reads the 9 square markers. Each is taken to sit in the middle of
       its square, so they give the grid; the corner markers' places are read off it.
    2. You touch 4 or more markers with the gripper. The arm reports where they are in metres, which
       ties camera pixels to the arm and gives the board's real size.
    3. You touch the marker on top of 2 to 4 pieces standing beside the board. That gives where the
       camera is, so markers on top of pieces are placed right however the camera is angled, and it
       gives the pieces' heights. Put the pieces in view, off the board and far apart, before looking.
    Saves marker_calibration.yaml (camera link and learned board), and can update calibration.yaml so the
    arm code that reads it today uses the same board.

    When the camera and ROS can't run in one program (camera on Windows, ROS in WSL), run it in two
    halves: `calibrate --save-view view.yaml` where the camera is, then `calibrate --view view.yaml`
    where ROS is. Keep the camera and the board still in between.
    """
    if args.view:
        seen = load_view(args.view)
        print(f'Using the board as seen in {args.view}. The camera and board must not have moved since.')
    else:
        camera = Camera.from_args(args)
        print('Looking at the empty board. Keep the camera and the board still from now on.')
        seen = look(camera, layout, frames=30)
    board = learn_board(seen, layout)
    if board is None:
        found = sum(i in seen for i in layout.square_ids)
        sys.exit(f'Only {found} of the 9 square markers are in view; at least 6 are needed. '
                 'Clear the board and check the camera sees all of it.')
    for name, ids in (('square', layout.square_ids), ('corner', layout.corner_ids)):
        missing = [i for i in ids if i not in seen]
        if missing:
            print(f'  {name} markers not seen: {missing}')
    if args.save_view:
        save_view(args.save_view, seen)
        print(f'\nSaved what the camera sees to {args.save_view}. Now, where ROS runs (with the arm driver up):')
        print(f'    python3 tools/check_markers.py calibrate --view {args.save_view}')
        return 0
    touch = [i for i in layout.corner_ids if i in seen]
    if len(touch) < 4:       # fill up with the outer squares, which are furthest apart
        touch += [i for i in (layout.square_ids[k] for k in (0, 2, 8, 6, 1, 5, 7, 3)) if i in seen][:4 - len(touch)]

    arm = connect_arm()
    print('\nFor each marker: jog the gripper (Kinova Web App or gamepad), pointing straight down, until the')
    print('closed fingertips touch the centre of the marker, then press Enter to record /get_tool.')
    print('s skips a marker, d finishes, and typing "x y z" (metres) records that position instead.\n')
    pairs, raised = [], []
    pieces = [i for i in sorted(seen) if layout.shape_of(i)]
    try:
        for marker_id in touch + [i for i in layout.corner_ids + layout.square_ids if i in seen and i not in touch]:
            optional = len(pairs) >= 4
            prompt = f'Marker {marker_id} ({role(layout, marker_id)})' + (' [extra, d to finish]' if optional else '')
            xyz = _ask_position(prompt + ': ', arm)
            if xyz == 'd' and optional:
                break
            if isinstance(xyz, list):
                pairs.append((seen[marker_id].centre, xyz))
        if len(pairs) >= 4:
            if pieces:
                print('\nNow the pieces standing beside the board, for the camera angle and their heights.')
                print('Fingertips on the centre of the marker on top of each one. Two far apart is enough;')
                print('three or four is better. s skips one, d finishes.')
            for marker_id in pieces:
                xyz = _ask_position(f'Piece marker {marker_id} ({role(layout, marker_id)}): ', arm)
                if xyz == 'd':
                    break
                if isinstance(xyz, list):
                    raised.append((seen[marker_id].centre, xyz, layout.shape_of(marker_id)))
    finally:
        _shutdown()
    if len(pairs) < 4:
        sys.exit(f'Only {len(pairs)} markers recorded; at least 4 are needed. Nothing saved.')

    table = [xyz[2] for _, xyz in pairs]
    table_z = sum(table) / len(table)
    camera_at = None
    if len(raised) < 2:
        print('\nWithout two piece tops the camera angle is unknown, so markers on top of pieces would be placed')
        print('as if they lay on the table: off by centimetres when the camera looks at an angle.')
        answer = input('Roughly where is the camera lens, in metres from the arm base ("x y z"), or Enter to skip: ')
        try:
            camera_at = [float(v) for v in answer.split()] if answer.strip() else None
        except ValueError:
            camera_at = None
        if camera_at is not None and len(camera_at) != 3:
            camera_at = None
    calibration = Calibration.fit_points([(p, xyz) for p, xyz in pairs] + [(p, xyz) for p, xyz, _ in raised],
                                         camera=camera_at, level=0.01)
    table_z = calibration.table_z
    grid_corners = {'corner_1': (0, 0), 'corner_3': (3, 0), 'corner_9': (3, 3), 'corner_7': (0, 3)}
    grid = {name: calibration.to_arm(board.pixel(u, v), table_z) for name, (u, v) in grid_corners.items()}
    edges = [math.dist(grid[a][:2], grid[b][:2]) / 3 for a, b in
             (('corner_1', 'corner_3'), ('corner_3', 'corner_9'), ('corner_9', 'corner_7'), ('corner_7', 'corner_1'))]
    size = sum(edges) / 4

    print(f'\nThe board: squares {size * 100:.1f} cm (edges from {min(edges) * 100:.1f} to {max(edges) * 100:.1f} cm).')
    print(f'The table is at z = {table_z:.3f} m; the touches differ by up to {1000 * (max(table) - min(table)):.0f} mm'
          ' in height (more than 10 mm: the table is tilted or a touch was off).')
    if len(pairs) > 4:      # with spare points, see how well each fits the others
        worst = max(math.dist(calibration.to_arm(pixel, xyz[2])[:2], xyz[:2]) for pixel, xyz in pairs)
        print(f'The worst touched board point is {worst * 1000:.1f} mm from where the camera puts it.')
    if calibration.camera is not None:
        cx, cy, cz = calibration.camera
        how = 'from the piece tops' if len(raised) >= 2 else 'as you gave it'
        print(f'The camera is at about ({cx:.2f}, {cy:.2f}, {cz:.2f}) m, {how}: '
              f'{math.hypot(cx, cy):.2f} m from the arm base and {cz - table_z:.2f} m above the table. '
              'Check that this is roughly right.')
        for pixel, xyz, shape in raised:
            flat = math.dist(Calibration(calibration.planes).to_arm(pixel, xyz[2])[:2], xyz[:2])
            fixed = math.dist(calibration.to_arm(pixel, xyz[2])[:2], xyz[:2])
            print(f'  {shape} top: {flat * 1000:.0f} mm off without the height correction, '
                  f'{fixed * 1000:.1f} mm with it')
    else:
        print('No height correction: markers on top of pieces are placed as if they lay on the table.')
    off = {i: d * size * 1000 for i, d in board.off_centre.items()}
    worst_square = max(off, key=off.get)
    print(f'Square markers are up to {off[worst_square]:.0f} mm from the middle of their squares '
          f'({role(layout, worst_square)}).' + ('  Over 10 mm: re-stick it.' if off[worst_square] > 10 else ''))
    for marker_id in layout.corner_ids:
        if marker_id in board.points:
            u, v = board.points[marker_id]
            print(f'  {role(layout, marker_id)} marker: {abs(u if u < 1.5 else u - 3) * size * 100:.1f} cm and '
                  f'{abs(v if v < 1.5 else v - 3) * size * 100:.1f} cm outside the grid corner')
    learned = {'square_size': round(size, 4),
               'points': {int(i): [round(u * size, 4), round(v * size, 4)] for i, (u, v) in board.points.items()}}
    for shape in ('X', 'O'):
        tops = [xyz[2] - table_z for _, xyz, s in raised if s == shape]
        if tops:
            learned[f'{shape.lower()}_height'] = round(sum(tops) / len(tops), 4)
            print(f'  {shape} pieces are {learned[f"{shape.lower()}_height"] * 100:.1f} cm tall')

    data = calibration.to_dict()
    data['board'] = learned
    with open(args.calibration, 'w') as f:
        f.write('# Written by tools/check_markers.py calibrate. Redo it if the camera, arm or board markers move.\n'
                '# planes: camera pixels to the arm base frame at the table. camera: where the lens is (metres),\n'
                '# for markers above the table. board: learned from the markers, in metres.\n')
        yaml.safe_dump(data, f, default_flow_style=None, sort_keys=False)
    print(f'\nSaved {args.calibration}.')
    _update_teach_file(grid, size)
    return 0


def save_view(path, seen):
    """Write the markers the camera saw, so calibrate can finish in another program (--view)."""
    with open(path, 'w') as f:
        f.write('# Markers seen by tools/check_markers.py calibrate --save-view: corners in pixels.\n')
        yaml.safe_dump({'markers': {int(i): m.corners.round(2).tolist() for i, m in seen.items()}}, f)


def load_view(path):
    if not os.path.exists(path):
        sys.exit(f'No {path}. Make it first, where the camera is: calibrate --save-view {path}')
    data = load_yaml_file(path)
    return {int(i): Marker(int(i), np.array(c, np.float64)) for i, c in data['markers'].items()}


def _ask_position(prompt, arm):
    """[x, y, z] read from the arm on Enter, typed as 'x y z', or 's' / 'd' for skip / done."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in ('s', 'd'):
            return answer
        if not answer:
            xyz = arm._tool()[:3]
        else:
            try:
                xyz = [float(v) for v in answer.split()]
            except ValueError:
                xyz = []
            if len(xyz) != 3:
                print('  Press Enter to read the arm, or type three numbers: x y z.')
                continue
        print(f'  recorded ({xyz[0]:.3f}, {xyz[1]:.3f}, {xyz[2]:.3f})')
        return list(xyz)


def _update_teach_file(grid, size):
    """Offer to put the learned board into calibration.yaml, which arm.py reads today."""
    from unbeatabot.teach import check, save

    path = os.path.join(PKG, 'config', 'calibration.yaml')
    with open(path) as f:
        cal = yaml.safe_load(f)
    cal['square_size'] = round(size, 4)
    for name in ('corner_1', 'corner_3', 'corner_7'):
        cal[name] = [round(v, 4) for v in grid[name]]
    print(f'\nFor calibration.yaml (what arm.py uses today): squares {size:.4f} m, ' +
          ', '.join(f'{name} {cal[name]}' for name in ('corner_1', 'corner_3', 'corner_7')))
    for warning in check(cal):
        print(f'WARNING: {warning}')
    print('Its tray spots are not changed; teach them with `ros2 run unbeatabot teach` (s keeps the rest).')
    if input('Update calibration.yaml with this board? [y/N] ').strip().lower() == 'y':
        save(cal, path)
        print(f'Saved {path}.')


# ---------------------------------------------------------------- move

def move(args, layout):
    """Move the arm above each marker in turn, asking before every move."""
    if args.hover < MIN_HOVER:
        sys.exit(f'--hover must be at least {MIN_HOVER} m, so the gripper never comes down onto the board.')
    calibration, table_z = load_calibration(args.calibration)
    seen = load_view(args.view) if args.view else look(Camera.from_args(args, photo_allowed=False), layout)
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
    parser.add_argument('--width', type=int, default=1280, help='camera picture width (default 1280)')
    parser.add_argument('--height', type=int, default=720, help='camera picture height (default 720)')
    parser.add_argument('--focus', type=int, default=15, help='fixed focus, or -1 for autofocus (default 15)')
    parser.add_argument('--image', help='a photo instead of the camera (camera and reach only)')
    parser.add_argument('--calibration', default=DEFAULT_CALIBRATION, help='where the calibration is kept')
    parser.add_argument('--save-view', help='calibrate: only look, and save what the camera sees to this file')
    parser.add_argument('--view', help='calibrate, reach, move: use a file from --save-view instead of the camera')
    parser.add_argument('--hover', type=float, default=0.10, help='metres above a marker (default 0.10)')
    parser.add_argument('--no-window', action='store_true', help='no live view; print the report only')
    parser.add_argument('--seconds', type=float, help='how long the camera step watches (default: until q)')
    args = parser.parse_args()
    layout = Layout.load(learned=False)
    if args.step != 'calibrate' and os.path.exists(args.calibration):
        with open(args.calibration) as f:
            board = (yaml.safe_load(f) or {}).get('board')
        if board:                           # use the board learned by calibrate
            layout = layout.with_board(board)
    step = {'camera': check_camera, 'calibrate': calibrate, 'reach': check_reach, 'move': move}[args.step]
    sys.exit(step(args, layout))


if __name__ == '__main__':
    main()
