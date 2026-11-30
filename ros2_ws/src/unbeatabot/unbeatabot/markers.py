"""Read the board, its squares and the tokens from ArUco markers. Plain OpenCV and numpy, no ROS.

Every piece carries a printed marker (config/markers.yaml, docs/markers.md):

- 4 corner markers just outside the grid, next to squares 1, 3, 9 and 7,
- 9 square markers, one in the middle of each square, hidden once a token sits on it,
- one marker on top of every X and every O token. Its ID says the shape, and on an X its top
  edge runs along one of the X's strokes, so its direction says how the X is turned.

    layout = Layout.load()                       # IDs and sizes from config/markers.yaml
    seen = detect(frame)                         # {id: Marker}
    board = read_board(seen, layout)             # 9-character string like game.py's, or None

Board coordinates are metres on the board itself: the origin is the grid's outer corner next to
square 1, u runs along the row towards square 3 and v down the column towards square 7.
Any four markers with known board coordinates (corners or empty squares) are enough to find it,
so a hand over part of the board does not lose it.

To move the arm with this, a Calibration maps pixels to the arm's base frame. It is fitted once
from markers whose arm positions were touched with the gripper, at the table and optionally at a
second height (token tops), and stays valid until the camera or the arm is moved.
"""
import math
import os
from dataclasses import dataclass, field, replace

import cv2
import numpy as np

EMPTY = ' '
COVERED = '?'           # a square whose marker is hidden but no token marker is seen on it


@dataclass
class Layout:
    """Which marker ID is which piece, and where the fixed ones sit on the board."""

    square_size: float = 0.11
    corner_offset: float = 0.035
    corner_ids: tuple = (0, 1, 2, 3)
    square_ids: tuple = tuple(range(10, 19))
    x_ids: tuple = tuple(range(20, 30))
    o_ids: tuple = tuple(range(30, 40))
    x_height: float = 0.03
    o_height: float = 0.03
    grip_offset: float = 0.0
    dictionary: str = 'DICT_4X4_50'
    print_mm: dict = field(default_factory=lambda: {'corner': 30, 'square': 30, 'x_token': 15, 'o_token': 30})
    points: dict = None     # {id: (u, v)} learned by calibration; None uses square_size and corner_offset

    @classmethod
    def load(cls, path=None, learned=True):
        """Read config/markers.yaml (the source tree's copy unless a path is given). With `learned`,
        a board learned by calibration (the `board` part of marker_calibration.yaml next to it)
        replaces the square size, marker positions and piece heights written in markers.yaml."""
        import yaml

        if path is None:
            path = os.path.join(os.path.dirname(__file__), '..', 'config', 'markers.yaml')
            if not os.path.exists(path):
                from ament_index_python.packages import get_package_share_directory
                path = os.path.join(get_package_share_directory('unbeatabot'), 'config', 'markers.yaml')
        with open(path) as f:
            data = yaml.safe_load(f)
        for key in ('corner_ids', 'square_ids', 'x_ids', 'o_ids'):
            data[key] = tuple(data[key])
        layout = cls(**data)
        board_file = os.path.join(os.path.dirname(path), 'marker_calibration.yaml')
        if learned and os.path.exists(board_file):
            with open(board_file) as f:
                board = (yaml.safe_load(f) or {}).get('board')
            if board:
                layout = layout.with_board(board)
        return layout

    def with_board(self, board):
        """A copy that uses a learned board: {'square_size': m, 'points': {id: [u, v]}} and optionally
        'x_height' and 'o_height', all in metres."""
        changes = {'square_size': float(board['square_size']),
                   'points': {int(i): (float(p[0]), float(p[1])) for i, p in board['points'].items()}}
        for key in ('x_height', 'o_height'):
            if key in board:
                changes[key] = float(board[key])
        return replace(self, **changes)

    def shape_of(self, marker_id):
        """'X' or 'O' for a token's marker, None for anything else."""
        return 'X' if marker_id in self.x_ids else 'O' if marker_id in self.o_ids else None

    def height_of(self, shape):
        """Metres from the table to the top of an 'X' or 'O' token, where its marker is."""
        return self.x_height if shape == 'X' else self.o_height

    def fixed_points(self):
        """{id: (u, v)} board coordinates of the corner and square markers' centres."""
        if self.points:
            return dict(self.points)
        s, o = self.square_size, self.corner_offset
        far = 3 * s + o
        points = dict(zip(self.corner_ids, [(-o, -o), (far, -o), (far, far), (-o, far)]))
        for square, marker_id in enumerate(self.square_ids, start=1):
            points[marker_id] = square_centre(square, s)
        return points


def square_centre(square, size):
    """(u, v) of square 1-9 in board coordinates."""
    row, col = divmod(square - 1, 3)
    return ((col + 0.5) * size, (row + 0.5) * size)


@dataclass
class Marker:
    """One marker as seen in a picture. corners are its own top-left, top-right, bottom-right,
    bottom-left in pixels, so the top edge is corners[0] to corners[1]."""

    id: int
    corners: np.ndarray

    @property
    def centre(self):
        """Where the diagonals cross: the marker's real centre even when it is seen at an angle."""
        p, r = self.corners[0], self.corners[2] - self.corners[0]
        q, s = self.corners[1], self.corners[3] - self.corners[1]
        cross = r[0] * s[1] - r[1] * s[0]
        if abs(cross) < 1e-9:
            return self.corners.mean(axis=0)
        t = ((q - p)[0] * s[1] - (q - p)[1] * s[0]) / cross
        return p + t * r

    @property
    def x_axis(self):
        """Pixel vector from the middle of the marker's left edge to the middle of its right edge."""
        c = self.corners
        return (c[1] + c[2]) / 2 - (c[0] + c[3]) / 2


# OpenCV 4.7 replaced the aruco functions with an ArucoDetector class. Ubuntu 24.04 (ROS Jazzy)
# ships 4.6 and pip ships newer, so support both.
_DETECTORS = {}


def _dictionary(name):
    return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))


def _detector(name):
    if name not in _DETECTORS:
        aruco = cv2.aruco
        if hasattr(aruco, 'ArucoDetector'):
            params = aruco.DetectorParameters()
            params.cornerRefinementMethod = aruco.CORNER_REFINE_SUBPIX
            detector = aruco.ArucoDetector(_dictionary(name), params)
            _DETECTORS[name] = detector.detectMarkers
        else:
            params = aruco.DetectorParameters_create()
            params.cornerRefinementMethod = aruco.CORNER_REFINE_SUBPIX
            dictionary = _dictionary(name)
            _DETECTORS[name] = lambda gray: aruco.detectMarkers(gray, dictionary, parameters=params)
    return _DETECTORS[name]


def marker_image(marker_id, pixels, dictionary='DICT_4X4_50'):
    """A pixels x pixels black-and-white picture of one marker, without the white margin."""
    aruco = cv2.aruco
    if hasattr(aruco, 'generateImageMarker'):
        return aruco.generateImageMarker(_dictionary(dictionary), marker_id, pixels)
    return aruco.drawMarker(_dictionary(dictionary), marker_id, pixels)


def _area(marker):
    return cv2.contourArea(marker.corners.astype(np.float32))


def detect(frame, dictionary='DICT_4X4_50'):
    """{id: Marker} for every marker in a BGR or grey picture. If an ID shows up twice, the larger wins."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    corners, ids, _ = _detector(dictionary)(gray)
    found = {}
    if ids is None:
        return found
    for c, i in zip(corners, ids.ravel()):
        marker = Marker(int(i), c.reshape(4, 2).astype(np.float64))
        old = found.get(marker.id)
        if old is None or _area(marker) > _area(old):
            found[marker.id] = marker
    return found


def _apply(h, point):
    p = h @ np.array([point[0], point[1], 1.0])
    return p[:2] / p[2]


def board_homography(seen, layout):
    """3x3 matrix taking pixels to board coordinates, from the corner and square markers in view.
    None if fewer than four are seen or they nearly lie on one line."""
    fixed = layout.fixed_points()
    ids = [i for i in seen if i in fixed]
    if len(ids) < 4:
        return None
    board = np.array([fixed[i] for i in ids], np.float64)
    hull = cv2.convexHull(board.astype(np.float32))
    if cv2.contourArea(hull) < 0.5 * layout.square_size ** 2:
        return None
    pixels = np.array([seen[i].centre for i in ids], np.float64)
    method = cv2.RANSAC if len(ids) >= 6 else 0      # with spare points, drop a misplaced marker
    h, _ = cv2.findHomography(pixels, board, method, 0.2 * layout.square_size)
    return h


@dataclass
class LearnedBoard:
    """The board as seen once while empty, in squares (1 = one square's side), from learn_board."""

    to_squares: np.ndarray      # 3x3: pixels to board coordinates in squares
    points: dict                # {id: (u, v)} in squares, for every board marker in view
    off_centre: dict            # {square marker id: how far it is from its square's centre, in squares}

    def pixel(self, u, v):
        """Where board point (u, v), in squares, is in the picture."""
        return _apply(np.linalg.inv(self.to_squares), (u, v))


def learn_board(seen, layout, need=6):
    """Learn where the board and its corner markers are, with nothing measured: each square marker
    is taken to sit in the middle of its square, so the square markers alone give the grid, in
    squares. The corner markers can then be anywhere near the corners; their place is read off.
    Take the picture with the board empty. None if fewer than `need` square markers are in view."""
    ids = [i for i in layout.square_ids if i in seen]
    if len(ids) < need:
        return None
    ideal = {i: square_centre(n, 1.0) for n, i in enumerate(layout.square_ids, start=1)}
    pixels = np.array([seen[i].centre for i in ids], np.float64)
    h, _ = cv2.findHomography(pixels, np.array([ideal[i] for i in ids], np.float64), 0)
    if h is None:
        return None
    points, off = {}, {}
    for i in ids:
        p = _apply(h, seen[i].centre)
        points[i] = (float(p[0]), float(p[1]))
        off[i] = float(math.hypot(p[0] - ideal[i][0], p[1] - ideal[i][1]))
    for i in layout.corner_ids:
        if i in seen:
            p = _apply(h, seen[i].centre)
            points[i] = (float(p[0]), float(p[1]))
    return LearnedBoard(h, points, off)


def locate_tokens(seen, layout, h=None, calibration=None):
    """{token id: square 1-9 when it is on the board, 0 when it is over a square whose own marker is
    still visible (held above it, not put down yet), None when it is off the board (the tray)}.

    A token's marker is on its top, above the board. Seen at an angle it looks shifted away from the
    camera, so with a calibration that knows where the camera is, each one is first moved to the
    point straight below it. None for the whole result if the board is not found.
    """
    if h is None:
        h = board_homography(seen, layout)
    if h is None:
        return None
    where = {}
    for marker_id, marker in seen.items():
        if layout.shape_of(marker_id) is None:
            continue
        pixel = marker.centre
        if calibration is not None and calibration.corrects_height():
            pixel = calibration.drop(pixel, layout.height_of(layout.shape_of(marker_id)))
        u, v = _apply(h, pixel)
        col, row = math.floor(u / layout.square_size), math.floor(v / layout.square_size)
        square = row * 3 + col + 1 if 0 <= col < 3 and 0 <= row < 3 else None
        if square is not None and layout.square_ids[square - 1] in seen:
            square = 0
        where[marker_id] = square
    return where


def read_board(seen, layout, calibration=None):
    """The board as a 9-character string (' ', 'X', 'O', row by row), or None if the board is not
    found or two tokens are on one square.

    A square whose own marker is hidden but has no token marker on it is COVERED ('?'): a hand,
    the arm, or a token whose marker was missed in this picture. It is never taken to be empty.
    """
    where = locate_tokens(seen, layout, calibration=calibration)
    if where is None:
        return None
    cells = [EMPTY] * 9
    for marker_id, square in where.items():
        if not square:
            continue
        if cells[square - 1] != EMPTY:
            return None
        cells[square - 1] = layout.shape_of(marker_id)
    for square, marker_id in enumerate(layout.square_ids, start=1):
        if cells[square - 1] == EMPTY and marker_id not in seen:
            cells[square - 1] = COVERED
    return ''.join(cells)


class MarkerWatcher:
    """Turns a stream of frames into the player's moves, like vision.MoveWatcher.

    update(frame, now) returns the square once exactly one new token of `player`'s shape has stayed
    put for `still` seconds. Nothing is decided while an empty square is COVERED. New robot tokens
    are just remembered. A token that disappears is taken to be hidden by a hand, not removed,
    until the board is completely empty again (a new game).
    """

    def __init__(self, player='X', still=1.0, layout=None, calibration=None):
        self.player, self.still = player, still
        self.layout = layout or Layout()
        self.calibration = calibration
        self.settled = None
        self._last = None
        self._since = None

    def update(self, frame, now):
        state = read_board(detect(frame, self.layout.dictionary), self.layout, self.calibration)
        if state is None:
            self._last = None
            return None
        if state != self._last:
            self._last, self._since = state, now
            return None
        if now - self._since < self.still:
            return None
        if any(state[i] == COVERED and (self.settled is None or self.settled[i] == EMPTY) for i in range(9)):
            return None                 # something hides an empty square: wait until it is clear
        if self.settled is None or state == EMPTY * 9:
            self.settled = state
            return None
        added = [i for i in range(9) if self.settled[i] == EMPTY and state[i] != EMPTY]
        if not added:
            return None
        mine = [i for i in added if state[i] == self.player]
        if len(mine) > 1:               # two of the player's tokens at once: wait until it is fixed
            return None
        self.settled = ''.join(state[i] if i in added else self.settled[i] for i in range(9))
        return mine[0] + 1 if mine else None


class Calibration:
    """Pixels to the arm's base frame, for a fixed camera looking at the table, possibly at an angle.

    The table is a homography from pixels to arm (x, y) at the table's height. A point above the table
    (a marker on top of a piece) is not where the table homography puts it: seen at an angle, it looks
    shifted away from the camera. Knowing where the camera is fixes that exactly: the point lies on the
    line from the camera through the table point the homography gives. The camera's position comes from
    touching points at another height (piece tops, see fit_points), or from a rough measurement; a few
    centimetres off there moves the corrected point by only a millimetre or two.

    Older files with two homographies (`planes` at two heights) still work the same way.
    """

    def __init__(self, planes, camera=None):
        self.planes = sorted(planes, key=lambda p: p[0])     # [(z, 3x3 homography)]
        self.camera = None if camera is None else np.asarray(camera, np.float64)    # (x, y, z) of the lens

    @property
    def table_z(self):
        return self.planes[0][0]

    @classmethod
    def fit(cls, *heights):
        """Fit from one or two (z, [(pixel, (x, y))]) lists, at least four points on each, spread out."""
        planes = []
        for z, pairs in heights:
            pixels = np.array([p for p, _ in pairs], np.float64)
            arm = np.array([a[:2] for _, a in pairs], np.float64)
            if len(pairs) < 4:
                raise ValueError(f'need at least 4 points at z={z}, got {len(pairs)}')
            h, _ = cv2.findHomography(pixels, arm, 0)
            if h is None:
                raise ValueError(f'the points at z={z} lie on a line')
            planes.append((float(z), h))
        return cls(planes)

    @classmethod
    def fit_points(cls, points, camera=None, level=0.005):
        """Fit from touched points [(pixel, (x, y, z))] at any heights.

        Points within `level` of the lowest height are the table: at least 4, spread out. Points
        higher than that (at least 2, ideally far apart) give where the camera is. Without them the
        camera position can be given as `camera` (x, y, z), measured roughly; with neither, markers
        above the table are placed as if they were on it.
        """
        low = min(xyz[2] for _, xyz in points)
        table = [(pixel, xyz) for pixel, xyz in points if xyz[2] - low <= level]
        raised = [(pixel, xyz) for pixel, xyz in points if xyz[2] - low > level]
        table_z = sum(xyz[2] for _, xyz in table) / len(table)
        calibration = cls.fit((table_z, [(pixel, xyz[:2]) for pixel, xyz in table]))
        if len(raised) >= 2:
            calibration.camera = calibration._camera_from(raised)
        elif camera is not None:
            calibration.camera = np.asarray(camera, np.float64)
        return calibration

    def _camera_from(self, raised):
        """The point nearest to every line from a raised point through the table point it hides."""
        a_sum, b_sum = np.zeros((3, 3)), np.zeros(3)
        for pixel, xyz in raised:
            below = np.array([*_apply(self.planes[0][1], pixel), self.table_z])
            d = np.asarray(xyz, np.float64) - below
            d /= np.linalg.norm(d)
            m = np.eye(3) - np.outer(d, d)
            a_sum += m
            b_sum += m @ below
        camera = np.linalg.lstsq(a_sum, b_sum, rcond=None)[0]
        if camera[2] <= self.table_z:
            raise ValueError('the raised points put the camera below the table: check the touches')
        return camera

    def to_arm(self, pixel, z):
        """(x, y, z) in the arm's base frame of the point at height z seen at this pixel."""
        z0, h0 = self.planes[0]
        p0 = _apply(h0, pixel)
        if self.camera is not None:
            c = self.camera
            t = (c[2] - z) / (c[2] - z0)
            p = c[:2] + (p0 - c[:2]) * t
        elif len(self.planes) > 1:
            z1, h1 = self.planes[-1]
            p = p0 + (z - z0) / (z1 - z0) * (_apply(h1, pixel) - p0)
        else:
            p = p0
        return (float(p[0]), float(p[1]), float(z))

    def to_pixel(self, x, y, z):
        """The pixel where the camera sees the arm-frame point (x, y, z)."""
        z0, h0 = self.planes[0]
        if self.camera is not None:
            c = self.camera
            t = (c[2] - z0) / (c[2] - z)
            x, y = c[0] + (x - c[0]) * t, c[1] + (y - c[1]) * t
        return _apply(np.linalg.inv(h0), (x, y))

    def drop(self, pixel, height):
        """The pixel straight below a point `height` above the table seen at `pixel`: where its base is."""
        x, y, _ = self.to_arm(pixel, self.table_z + height)
        return self.to_pixel(x, y, self.table_z)

    def corrects_height(self):
        return self.camera is not None or len(self.planes) > 1

    def to_dict(self):
        data = {'planes': [{'z': z, 'homography': h.tolist()} for z, h in self.planes]}
        if self.camera is not None:
            data['camera'] = [round(float(v), 4) for v in self.camera]
        return data

    @classmethod
    def from_dict(cls, data):
        return cls([(p['z'], np.array(p['homography'], np.float64)) for p in data['planes']], data.get('camera'))

    def save(self, path):
        import yaml

        with open(path, 'w') as f:
            f.write('# Pixels to the arm base frame for the fixed camera. Refit if the camera or arm moves.\n')
            yaml.safe_dump(self.to_dict(), f)

    @classmethod
    def load(cls, path):
        import yaml

        with open(path) as f:
            return cls.from_dict(yaml.safe_load(f))


def calibration_path():
    """config/marker_calibration.yaml: the source tree's copy if there is one, else the installed one."""
    path = os.path.join(os.path.dirname(__file__), '..', 'config', 'marker_calibration.yaml')
    if os.path.exists(path):
        return path
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory('unbeatabot'), 'config', 'marker_calibration.yaml')
    except Exception:
        return path


def load_calibration(path=None):
    """The saved Calibration, or None if there is none yet."""
    path = path or calibration_path()
    return Calibration.load(path) if os.path.exists(path) else None


def _normalise(angle):
    """Degrees in (-180, 180]."""
    a = math.fmod(angle, 360.0)
    a = a - 360.0 if a > 180.0 else a + 360.0 if a <= -180.0 else a
    return a


def token_pose(marker, calibration, layout, table_z=None):
    """(x, y, z, angle) of a token in the arm's base frame. z is the table under it (the
    calibration's table unless given), angle is the direction of its marker's top edge in degrees
    about the arm's z axis."""
    table_z = calibration.table_z if table_z is None else table_z
    top = table_z + layout.height_of(layout.shape_of(marker.id))
    x0, y0, _ = calibration.to_arm(marker.centre, top)
    # Average all four edges in the arm frame: the top and bottom edges run along the marker's
    # x axis, and the side edges do once turned a quarter turn. One edge alone is a few degrees noisy.
    a = np.array([calibration.to_arm(c, top)[:2] for c in marker.corners])
    along = [a[1] - a[0], a[2] - a[3]]
    across = [a[3] - a[0], a[2] - a[1]]
    turn = 1.0 if along[0][0] * across[0][1] - along[0][1] * across[0][0] < 0 else -1.0
    total = sum(v / np.linalg.norm(v) for v in along)
    total = total + sum(np.array([-turn * v[1], turn * v[0]]) / np.linalg.norm(v) for v in across)
    return (x0, y0, float(table_z), math.degrees(math.atan2(total[1], total[0])))


def grip_yaws(angle, layout):
    """The four tool yaws (theta_z) that grip a token turned by `angle`: an X looks the same
    every 90 degrees, and an O any way. Pass them to wrist.choose_yaw to keep a reachable one."""
    return [_normalise(angle + layout.grip_offset + 90.0 * k) for k in range(4)]


def square_targets(seen, layout, calibration, table_z=None):
    """{square: (x, y, z)} centres of the 9 squares in the arm's base frame, from where the board is
    in this picture. None if the board is not found. Replaces teaching the board's corners."""
    h = board_homography(seen, layout)
    if h is None:
        return None
    to_pixels = np.linalg.inv(h)
    table_z = calibration.table_z if table_z is None else table_z
    return {square: calibration.to_arm(_apply(to_pixels, square_centre(square, layout.square_size)), table_z)
            for square in range(1, 10)}


def free_tokens(seen, layout, calibration, shape, table_z=None):
    """[(id, (x, y, z, angle))] of the `shape` tokens that are not on the board, lowest ID first."""
    where = locate_tokens(seen, layout, calibration=calibration)
    if where is None:
        where = {i: None for i in seen if layout.shape_of(i)}
    return [(i, token_pose(seen[i], calibration, layout, table_z))
            for i in sorted(where) if where[i] is None and layout.shape_of(i) == shape]
