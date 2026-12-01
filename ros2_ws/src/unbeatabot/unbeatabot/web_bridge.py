"""Let a web page watch and play the game: a small HTTP bridge to the game's ROS topics.

    ros2 run unbeatabot web_bridge --ros-args -p port:=8780

Start it next to the game manager (the launch file does: `web:=true`). The web app in web/ connects to
http://localhost:8780. Plain HTTP and Server-Sent Events, standard library only.

    GET  /api/events             a stream of events: `state` (the /game_state JSON), `status` (is the game
                                 manager, the arm and the camera up, and the board the camera reads)
    GET  /api/calibration        the saved board calibration (config/calibration.yaml)
    POST /api/calibration/start  start an interactive marker calibration session
    POST /api/calibration/record record the tool pose (/get_tool or xyz) for a marker
    POST /api/calibration/skip   skip a marker in the active calibration session
    POST /api/calibration/finish fit camera/board calibration and write YAML configs
    POST /api/player_move        {"square": 5}   the same as a message on /player_move
    POST /api/new_game           the same as an empty message on /new_game
    POST /api/resume             the same as an empty message on /resume

A web page can only send these from an origin in `origins` (default: localhost:3000 and the Vercel app), so
another site you happen to have open cannot move the arm.

The server part is plain Python and takes the ROS actions as arguments, so it can be tested without ROS.
"""
import inspect
import json
import math
import os
import queue
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_ORIGINS = ('http://localhost:3000', 'http://127.0.0.1:3000', 'https://unbeatabot.vercel.app',
                   'https://unbeatabot.eszain.me')
KEEPALIVE = 15.0        # seconds of silence before a comment line keeps the stream open
MIN_BOARD_TOUCHES = 4
_CORNER_SQUARES = (1, 3, 9, 7)
_OUTER_SQUARE_ORDER = (0, 2, 8, 6, 1, 5, 7, 3)


def config_dir():
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory('unbeatabot'), 'config')
    except Exception:       # running from the source tree
        return os.path.join(os.path.dirname(__file__), '..', 'config')


def read_calibration(directory=None):
    """The saved board calibration in the shape the web app wants, in metres."""
    from unbeatabot.board import load_yaml
    cal = load_yaml(os.path.join(directory or config_dir(), 'calibration.yaml'))
    corners = {k: [round(v, 4) for v in cal[k][:2]] for k in ('corner_1', 'corner_3', 'corner_7', 'corner_9') if k in cal}
    return {'source': 'robot', 'squareSize': cal['square_size'], 'tableZ': cal['corner_1'][2],
            'corners': corners, 'tray': len(cal.get('tray', []))}


class Hub:
    """The latest game state, status and camera board, and everyone listening for changes."""

    def __init__(self):
        self.state = None           # the /game_state JSON text
        self.status = {'game': False, 'arm': False, 'camera': False, 'seen': None}
        self._listeners = set()
        self._lock = threading.Lock()

    def _send(self, event, data):
        with self._lock:
            for listener in list(self._listeners):
                listener.put((event, data))

    def set_state(self, text):
        self.state = text
        self._send('state', text)

    def set_status(self, **fields):
        merged = {**self.status, **fields}
        if merged != self.status:
            self.status = merged
            self._send('status', json.dumps(merged))

    def listen(self):
        """A queue of (event, data), with the current state and status already in it."""
        mailbox = queue.Queue()
        with self._lock:
            if self.state is not None:
                mailbox.put(('state', self.state))
            mailbox.put(('status', json.dumps(self.status)))
            self._listeners.add(mailbox)
        return mailbox

    def forget(self, mailbox):
        with self._lock:
            self._listeners.discard(mailbox)


class _BridgeError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _marker_role(layout, marker_id):
    if marker_id in layout.corner_ids:
        return f'corner by square {_CORNER_SQUARES[layout.corner_ids.index(marker_id)]}'
    if marker_id in layout.square_ids:
        return f'square {layout.square_ids.index(marker_id) + 1}'
    shape = layout.shape_of(marker_id)
    return f'{shape} piece' if shape else 'unknown marker'


def _parse_xyz(value, name='xyz'):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise _BridgeError(400, f'{name} must be [x, y, z] in metres')
    out = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
            raise _BridgeError(400, f'{name} must contain finite numbers')
        out.append(float(item))
    return out


def _parse_markers(raw_markers):
    import numpy as np
    from unbeatabot.markers import Marker

    if not isinstance(raw_markers, dict):
        raise _BridgeError(400, 'markers must be an object mapping marker IDs to corners or centres')
    seen = {}
    for raw_id, value in raw_markers.items():
        if isinstance(raw_id, bool):
            raise _BridgeError(400, f'invalid marker ID: {raw_id!r}')
        try:
            marker_id = int(raw_id)
        except (TypeError, ValueError):
            raise _BridgeError(400, f'invalid marker ID: {raw_id!r}')
        if isinstance(value, Marker):
            seen[marker_id] = value
            continue
        if not isinstance(value, (list, tuple)):
            raise _BridgeError(400, f'marker {marker_id} must be 4 corners or [x, y]')
        if len(value) == 2 and all(not isinstance(v, (list, tuple)) for v in value):
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
                raise _BridgeError(400, f'marker {marker_id} centre must be finite numbers')
            cx, cy = float(value[0]), float(value[1])
            corners = np.array([[cx - 1.0, cy - 1.0], [cx + 1.0, cy - 1.0],
                                [cx + 1.0, cy + 1.0], [cx - 1.0, cy + 1.0]], np.float64)
            seen[marker_id] = Marker(marker_id, corners)
        elif len(value) == 4:
            pts = []
            for pt in value:
                if (not isinstance(pt, (list, tuple)) or len(pt) != 2 or
                        any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in pt)):
                    raise _BridgeError(400, f'marker {marker_id} corners must be four [x, y] pairs')
                pts.append([float(pt[0]), float(pt[1])])
            seen[marker_id] = Marker(marker_id, np.array(pts, np.float64))
        else:
            raise _BridgeError(400, f'marker {marker_id} must have 4 corners or a [x, y] centre')
    return seen


def _load_layout(directory=None):
    from unbeatabot.markers import Layout

    if directory:
        candidate = os.path.join(directory, 'markers.yaml')
        if os.path.exists(candidate):
            return Layout.load(candidate, learned=False)
    return Layout.load(learned=False)


def _capture_markers(layout, camera=None, view=None, frames=15):
    import cv2
    import numpy as np
    import yaml
    from unbeatabot.camera_input import open_camera
    from unbeatabot.markers import Marker, detect

    if view:
        if not os.path.exists(view):
            raise _BridgeError(400, f'View file not found: {view!r}')
        with open(view) as f:
            data = yaml.safe_load(f) or {}
        if 'markers' not in data or not isinstance(data['markers'], dict):
            raise _BridgeError(400, f'Invalid view file {view!r}: missing markers map')
        return {int(i): Marker(int(i), np.array(c, np.float64)) for i, c in data['markers'].items()}

    source = '0' if camera in (None, '') else str(camera)
    if os.path.isfile(source) and source.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp')):
        frame = cv2.imread(source)
        if frame is None:
            raise _BridgeError(400, f'Cannot read image {source!r}')
        return detect(frame, layout.dictionary)

    cap = open_camera(source, focus=15)
    if not cap.isOpened():
        cap.release()
        raise _BridgeError(503, f'Cannot open camera {source!r}. Pass a camera stream URL, view file, or markers.')
    try:
        for _ in range(5):
            cap.read()
        found, read_count = {}, 0
        for _ in range(frames):
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            read_count += 1
            for marker_id, marker in detect(frame, layout.dictionary).items():
                found.setdefault(marker_id, []).append(marker.corners)
        if read_count == 0:
            raise _BridgeError(503, f'Camera {source!r} did not deliver any frames.')
        return {i: Marker(i, np.median(c, axis=0)) for i, c in found.items() if len(c) >= max(1, read_count / 2)}
    finally:
        cap.release()


def _call_look(look_fn, layout, camera=None, view=None):
    sig = inspect.signature(look_fn)
    params = sig.parameters
    accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    kwargs = {}
    if accepts_kwargs or 'camera' in params:
        kwargs['camera'] = camera
    if accepts_kwargs or 'view' in params:
        kwargs['view'] = view
    if accepts_kwargs or 'layout' in params:
        kwargs['layout'] = layout
    return look_fn(**kwargs)


def _next_pending_index(steps, after_idx):
    for i in range(after_idx + 1, len(steps)):
        if steps[i]['status'] == 'pending':
            return i
    for i in range(0, after_idx + 1):
        if steps[i]['status'] == 'pending':
            return i
    return len(steps)


class _CalibrationManager:
    """Thread-safe interactive marker calibration state machine."""

    def __init__(self, actions, directory=None):
        self._actions = actions
        self._directory = directory
        self._lock = threading.Lock()
        self._session = None

    def _snapshot(self, session):
        steps = [dict(s) for s in session['steps']]
        board_steps = [s for s in steps if s['kind'] == 'board']
        piece_steps = [s for s in steps if s['kind'] == 'piece']
        recorded_board = sum(1 for s in board_steps if s['status'] == 'recorded')
        recorded_pieces = sum(1 for s in piece_steps if s['status'] == 'recorded')
        return {
            'sessionId': session['sessionId'],
            'steps': steps,
            'currentIndex': session['currentIndex'],
            'boardCount': len(board_steps),
            'pieceCount': len(piece_steps),
            'recordedBoard': recorded_board,
            'recordedPieces': recorded_pieces,
            'minBoard': MIN_BOARD_TOUCHES,
            'canFinish': recorded_board >= MIN_BOARD_TOUCHES,
        }

    def _select_step(self, session, body):
        req_sid = body.get('sessionId')
        if req_sid is not None and req_sid != session['sessionId']:
            raise _BridgeError(400, 'Calibration session mismatch; start a new calibration session.')
        steps = session['steps']
        marker_id = body.get('markerId')
        if marker_id is None:
            idx = session['currentIndex']
            if idx >= len(steps):
                raise _BridgeError(400, 'No pending marker selected; pass markerId to update a specific marker.')
            return idx, steps[idx]
        if isinstance(marker_id, bool) or not isinstance(marker_id, int):
            raise _BridgeError(400, 'markerId must be an integer')
        for idx, step in enumerate(steps):
            if step['id'] == marker_id:
                return idx, step
        raise _BridgeError(400, f'Marker {marker_id} is not in the current calibration session.')

    def start(self, body):
        from unbeatabot.markers import learn_board

        layout = _load_layout(self._directory)
        raw_markers = body.get('markers')
        camera = body.get('camera')
        view = body.get('view')
        if raw_markers is not None:
            seen = _parse_markers(raw_markers)
        elif 'look' in self._actions and self._actions['look'] is not None:
            try:
                seen = _parse_markers(_call_look(self._actions['look'], layout, camera=camera, view=view))
            except _BridgeError:
                raise
            except FileNotFoundError as exc:
                raise _BridgeError(400, str(exc))
            except Exception as exc:
                raise _BridgeError(503, f'Cannot capture markers: {exc}')
        elif view is not None or camera is not None:
            seen = _capture_markers(layout, camera=camera, view=view)
        else:
            raise _BridgeError(503, 'No camera or markers source available. Pass markers, camera, or view.')

        board = learn_board(seen, layout)
        if board is None:
            found = sum(i in seen for i in layout.square_ids)
            raise _BridgeError(
                400,
                f'Only {found} of the 9 square markers are in view; at least 6 are needed. '
                'Clear the board and check the camera sees all of it.',
            )

        touch = [i for i in layout.corner_ids if i in seen]
        if len(touch) < MIN_BOARD_TOUCHES:
            touch += [i for i in (layout.square_ids[k] for k in _OUTER_SQUARE_ORDER)
                      if i in seen][:MIN_BOARD_TOUCHES - len(touch)]
        extra_board = [i for i in layout.corner_ids + layout.square_ids if i in seen and i not in touch]
        pieces = [i for i in sorted(seen) if layout.shape_of(i)]

        steps = []
        for marker_id in touch:
            steps.append({'id': int(marker_id), 'kind': 'board', 'role': _marker_role(layout, marker_id),
                          'shape': None, 'required': True, 'status': 'pending', 'xyz': None})
        for marker_id in extra_board:
            steps.append({'id': int(marker_id), 'kind': 'board', 'role': _marker_role(layout, marker_id),
                          'shape': None, 'required': False, 'status': 'pending', 'xyz': None})
        for marker_id in pieces:
            steps.append({'id': int(marker_id), 'kind': 'piece', 'role': _marker_role(layout, marker_id),
                          'shape': layout.shape_of(marker_id), 'required': False, 'status': 'pending', 'xyz': None})

        session = {
            'sessionId': uuid.uuid4().hex[:12],
            'layout': layout,
            'seen': seen,
            'board': board,
            'steps': steps,
            'pairs': {},
            'raised': {},
            'currentIndex': 0 if steps else 0,
        }
        with self._lock:
            self._session = session
            return self._snapshot(session)

    def record(self, body):
        with self._lock:
            if self._session is None:
                raise _BridgeError(400, 'No active calibration session. Call /api/calibration/start first.')
            session_id = self._session['sessionId']
            step_idx, step = self._select_step(self._session, body)
            marker_id = step['id']

        raw_xyz = body.get('xyz')
        if raw_xyz is not None:
            xyz = _parse_xyz(raw_xyz)
        else:
            get_tool = self._actions.get('get_tool')
            if get_tool is None:
                raise _BridgeError(503, 'The /get_tool service is not available on this bridge.')
            try:
                xyz = _parse_xyz(get_tool(), name='get_tool')
            except _BridgeError:
                raise
            except Exception as exc:
                raise _BridgeError(503, f'Cannot read /get_tool: {exc}')

        with self._lock:
            if self._session is None or self._session['sessionId'] != session_id:
                raise _BridgeError(400, 'Calibration session changed while reading tool pose; retry.')
            step = self._session['steps'][step_idx]
            step['status'] = 'recorded'
            step['xyz'] = xyz
            centre = self._session['seen'][marker_id].centre
            if step['kind'] == 'board':
                self._session['pairs'][marker_id] = (centre, xyz)
            else:
                self._session['raised'][marker_id] = (centre, xyz, step['shape'])
            self._session['currentIndex'] = _next_pending_index(self._session['steps'], step_idx)
            payload = self._snapshot(self._session)
            payload['recorded'] = {'markerId': marker_id, 'xyz': xyz}
            return payload

    def skip(self, body):
        with self._lock:
            if self._session is None:
                raise _BridgeError(400, 'No active calibration session. Call /api/calibration/start first.')
            step_idx, step = self._select_step(self._session, body)
            marker_id = step['id']
            step['status'] = 'skipped'
            step['xyz'] = None
            self._session['pairs'].pop(marker_id, None)
            self._session['raised'].pop(marker_id, None)
            self._session['currentIndex'] = _next_pending_index(self._session['steps'], step_idx)
            return self._snapshot(self._session)

    def finish(self, body):
        import yaml
        from unbeatabot.markers import Calibration
        from unbeatabot.teach import check as check_teach, save as save_teach

        camera_at = body.get('cameraAt')
        if camera_at is not None:
            camera_at = _parse_xyz(camera_at, name='cameraAt')
        update_teach = body.get('updateTeach', True)
        if not isinstance(update_teach, bool):
            raise _BridgeError(400, 'updateTeach must be a boolean')

        with self._lock:
            if self._session is None:
                raise _BridgeError(400, 'No active calibration session. Call /api/calibration/start first.')
            req_sid = body.get('sessionId')
            if req_sid is not None and req_sid != self._session['sessionId']:
                raise _BridgeError(400, 'Calibration session mismatch; start a new calibration session.')
            pairs = list(self._session['pairs'].values())
            raised = list(self._session['raised'].values())
            board = self._session['board']

        if len(pairs) < MIN_BOARD_TOUCHES:
            raise _BridgeError(
                400,
                f'Only {len(pairs)} board markers recorded; at least {MIN_BOARD_TOUCHES} are needed.',
            )

        try:
            calibration = Calibration.fit_points(
                [(p, xyz) for p, xyz in pairs] + [(p, xyz) for p, xyz, _ in raised],
                camera=camera_at,
                level=0.01,
            )
        except ValueError as exc:
            raise _BridgeError(400, str(exc))

        table_z = float(calibration.table_z)
        grid_corners = {'corner_1': (0, 0), 'corner_3': (3, 0), 'corner_9': (3, 3), 'corner_7': (0, 3)}
        grid = {name: calibration.to_arm(board.pixel(u, v), table_z) for name, (u, v) in grid_corners.items()}
        edges = [
            math.dist(grid[a][:2], grid[b][:2]) / 3.0
            for a, b in (('corner_1', 'corner_3'), ('corner_3', 'corner_9'),
                         ('corner_9', 'corner_7'), ('corner_7', 'corner_1'))
        ]
        size = sum(edges) / 4.0

        table_heights = [xyz[2] for _, xyz in pairs]
        table_spread_mm = round(1000.0 * (max(table_heights) - min(table_heights)), 1)
        worst_board_error_mm = (
            round(max(math.dist(calibration.to_arm(pixel, xyz[2])[:2], xyz[:2]) for pixel, xyz in pairs) * 1000.0, 1)
            if len(pairs) > MIN_BOARD_TOUCHES else None
        )
        off = {i: d * size * 1000.0 for i, d in board.off_centre.items()}
        worst_square_off_centre_mm = round(max(off.values()), 1) if off else 0.0

        raised_errors_mm = []
        if calibration.camera is not None:
            flat_cal = Calibration(calibration.planes)
            for pixel, xyz, shape in raised:
                flat = math.dist(flat_cal.to_arm(pixel, xyz[2])[:2], xyz[:2])
                fixed = math.dist(calibration.to_arm(pixel, xyz[2])[:2], xyz[:2])
                raised_errors_mm.append({
                    'shape': shape,
                    'flatMm': round(flat * 1000.0, 1),
                    'fixedMm': round(fixed * 1000.0, 1),
                })

        learned = {
            'square_size': round(size, 4),
            'points': {int(i): [round(u * size, 4), round(v * size, 4)] for i, (u, v) in board.points.items()},
        }
        for shape in ('X', 'O'):
            tops = [xyz[2] - table_z for _, xyz, s in raised if s == shape]
            if tops:
                learned[f'{shape.lower()}_height'] = round(sum(tops) / len(tops), 4)

        target_dir = self._directory or config_dir()
        os.makedirs(target_dir, exist_ok=True)
        marker_cal_path = os.path.join(target_dir, 'marker_calibration.yaml')
        data = calibration.to_dict()
        data['board'] = learned
        with open(marker_cal_path, 'w') as f:
            f.write('# Written by web_bridge interactive calibration. Redo it if the camera, arm or board markers move.\n'
                    '# planes: camera pixels to the arm base frame at the table. camera: where the lens is (metres),\n'
                    '# for markers above the table. board: learned from the markers, in metres.\n')
            yaml.safe_dump(data, f, default_flow_style=None, sort_keys=False)

        warnings = []
        cal_path = os.path.join(target_dir, 'calibration.yaml')
        if update_teach:
            if os.path.exists(cal_path):
                with open(cal_path) as f:
                    cal = yaml.safe_load(f) or {}
            else:
                cal = {'tray': []}
            cal['square_size'] = round(size, 4)
            for name in ('corner_1', 'corner_3', 'corner_7', 'corner_9'):
                cal[name] = [round(v, 4) for v in grid[name]]
            cal.setdefault('tray', [])
            warnings = check_teach(cal)
            save_teach(cal, cal_path)

        cal_payload = read_calibration(target_dir) if os.path.exists(cal_path) else None
        return {
            'ok': True,
            'calibration': cal_payload,
            'summary': {
                'squareSize': round(size, 4),
                'tableZ': round(table_z, 4),
                'tableSpreadMm': table_spread_mm,
                'worstBoardErrorMm': worst_board_error_mm,
                'worstSquareOffCentreMm': worst_square_off_centre_mm,
                'camera': [round(float(v), 4) for v in calibration.camera] if calibration.camera is not None else None,
                'xHeight': learned.get('x_height'),
                'oHeight': learned.get('o_height'),
                'raisedErrorsMm': raised_errors_mm,
                'warnings': warnings,
            },
        }


def make_server(hub, actions, host='127.0.0.1', port=8780, origins=DEFAULT_ORIGINS, directory=None):
    """An HTTP server for the bridge. `actions` has move(square), new_game() and resume()."""
    calibration_mgr = _CalibrationManager(actions, directory=directory)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *args):
            pass

        def _allowed(self):
            origin = self.headers.get('Origin')
            return origin is None or origin in origins

        def _headers(self, status, content_type='application/json', extra=()):
            self.send_response(status)
            origin = self.headers.get('Origin')
            if origin in origins:
                self.send_header('Access-Control-Allow-Origin', origin)
                self.send_header('Vary', 'Origin')
            self.send_header('Content-Type', content_type)
            for key, value in extra:
                self.send_header(key, value)

        def _reply(self, status, body):
            data = json.dumps(body).encode()
            self._headers(status, extra=[('Content-Length', str(len(data)))])
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            if not self._allowed():
                return self._reply(403, {'error': 'origin not allowed'})
            self._headers(204, extra=[('Access-Control-Allow-Methods', 'GET, POST, OPTIONS'),
                                      ('Access-Control-Allow-Headers', 'Content-Type'),
                                      ('Access-Control-Allow-Private-Network', 'true'),
                                      ('Content-Length', '0')])
            self.end_headers()

        def do_GET(self):
            if not self._allowed():
                return self._reply(403, {'error': 'origin not allowed'})
            if self.path == '/api/calibration':
                try:
                    return self._reply(200, read_calibration(directory))
                except Exception as error:
                    return self._reply(500, {'error': f'cannot read the calibration: {error}'})
            if self.path != '/api/events':
                return self._reply(404, {'error': 'not found'})
            self._headers(200, 'text/event-stream', [('Cache-Control', 'no-cache'), ('Connection', 'keep-alive')])
            self.end_headers()
            mailbox = hub.listen()
            try:
                while True:
                    try:
                        event, data = mailbox.get(timeout=KEEPALIVE)
                        self.wfile.write(f'event: {event}\ndata: {data}\n\n'.encode())
                    except queue.Empty:
                        self.wfile.write(b': keepalive\n\n')
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                hub.forget(mailbox)

        def _read_json_object(self, raw):
            if not raw:
                return {}
            try:
                parsed = json.loads(raw)
            except ValueError:
                raise _BridgeError(400, 'invalid JSON request body')
            if parsed is None:
                return {}
            if not isinstance(parsed, dict):
                raise _BridgeError(400, 'request body must be a JSON object')
            return parsed

        def do_POST(self):
            if not self._allowed():
                return self._reply(403, {'error': 'origin not allowed'})
            length = int(self.headers.get('Content-Length') or 0)
            raw = self.rfile.read(length) if length else b''
            if self.path == '/api/player_move':
                try:
                    square = json.loads(raw or b'{}').get('square')
                except (ValueError, AttributeError):
                    square = None
                if not isinstance(square, int) or isinstance(square, bool) or not 1 <= square <= 9:
                    return self._reply(400, {'error': 'send {"square": 1 to 9}'})
                actions['move'](square)
                return self._reply(200, {'ok': True})
            if self.path == '/api/new_game':
                actions['new_game']()
                return self._reply(200, {'ok': True})
            if self.path == '/api/resume':
                actions['resume']()
                return self._reply(200, {'ok': True})
            if self.path in ('/api/calibration/start', '/api/calibration/record',
                             '/api/calibration/skip', '/api/calibration/finish'):
                try:
                    body = self._read_json_object(raw)
                    if self.path == '/api/calibration/start':
                        return self._reply(200, calibration_mgr.start(body))
                    if self.path == '/api/calibration/record':
                        return self._reply(200, calibration_mgr.record(body))
                    if self.path == '/api/calibration/skip':
                        return self._reply(200, calibration_mgr.skip(body))
                    return self._reply(200, calibration_mgr.finish(body))
                except _BridgeError as err:
                    return self._reply(err.status, {'error': err.message})
            return self._reply(404, {'error': 'not found'})

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def main(args=None):
    import rclpy
    from kinova_gen3_interfaces.srv import GetTool
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Empty, Int8, String

    rclpy.init(args=args)
    node = rclpy.create_node('web_bridge')
    port = node.declare_parameter('port', 8780).value
    host = node.declare_parameter('host', '0.0.0.0').value
    origins = tuple(node.declare_parameter('origins', list(DEFAULT_ORIGINS)).value)
    default_camera = node.declare_parameter('camera', '').value
    default_view = node.declare_parameter('view', '').value
    hub = Hub()

    # /game_state is latched by the game manager, so ask for the last one on starting up
    node.create_subscription(String, 'game_state', lambda m: hub.set_state(m.data),
                             QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(String, 'board_state', lambda m: hub.set_status(seen=m.data), 10)
    moves, new_games, resumes = (node.create_publisher(Int8, 'player_move', 10),
                                 node.create_publisher(Empty, 'new_game', 10),
                                 node.create_publisher(Empty, 'resume', 10))
    get_tool_client = node.create_client(GetTool, 'get_tool')

    def get_tool():
        if not get_tool_client.service_is_ready():
            if not get_tool_client.wait_for_service(timeout_sec=1.0):
                raise RuntimeError('The /get_tool service is not available. Start the arm driver (or fake_arm) first.')
        done = threading.Event()
        box = {}
        future = get_tool_client.call_async(GetTool.Request())

        def on_done(f):
            try:
                box['result'] = f.result()
            except Exception as exc:
                box['error'] = exc
            finally:
                done.set()

        future.add_done_callback(on_done)
        if not done.wait(timeout=5.0):
            raise RuntimeError('/get_tool timed out after 5 s.')
        if 'error' in box:
            raise RuntimeError(f'/get_tool failed: {box["error"]}')
        tool = box.get('result')
        if tool is None:
            raise RuntimeError('/get_tool returned no result.')
        return [float(tool.x), float(tool.y), float(tool.z)]

    def look_markers(layout, camera=None, view=None):
        chosen_view = view if view not in (None, '') else default_view
        chosen_camera = camera if camera not in (None, '') else default_camera
        return _capture_markers(layout, camera=chosen_camera, view=chosen_view)

    actions = {'move': lambda square: moves.publish(Int8(data=square)),
               'new_game': lambda: new_games.publish(Empty()),
               'resume': lambda: resumes.publish(Empty()),
               'get_tool': get_tool,
               'look': look_markers}

    def look():
        services = {name for name, _ in node.get_service_names_and_types()}
        camera = node.count_publishers('board_state') > 0
        hub.set_status(game=node.count_publishers('game_state') > 0, arm='/get_tool' in services, camera=camera,
                       **({} if camera else {'seen': None}))

    node.create_timer(1.0, look)
    server = make_server(hub, actions, host, port, origins)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    node.get_logger().info(f'Web bridge on http://{host}:{port} for {", ".join(origins)}')
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
