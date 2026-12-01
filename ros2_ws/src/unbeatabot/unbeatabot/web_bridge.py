"""Let a web page watch and play the game: a small HTTP bridge to the game's ROS topics.

    ros2 run unbeatabot web_bridge --ros-args -p port:=8780

Start it next to the game manager (the launch file does: `web:=true`). The web app in web/ connects to
http://localhost:8780. Plain HTTP and Server-Sent Events, standard library only.

    GET  /api/events        a stream of events: `state` (the /game_state JSON), `status` (is the game
                            manager, the arm and the camera up, and the board the camera reads) and `calibration`
    GET  /api/calibration   the saved board calibration (config/calibration.yaml)
    POST /api/player_move   {"square": 5}   the same as a message on /player_move
    POST /api/new_game      the same as an empty message on /new_game
    POST /api/resume        the same as an empty message on /resume

A web page can only send these from an origin in `origins` (default: the web app on localhost:3000), so
another site you happen to have open cannot move the arm.

The server part is plain Python and takes the ROS actions as arguments, so it can be tested without ROS.
"""
import json
import os
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_ORIGINS = ('http://localhost:3000', 'http://127.0.0.1:3000')
KEEPALIVE = 15.0        # seconds of silence before a comment line keeps the stream open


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


def make_server(hub, actions, host='127.0.0.1', port=8780, origins=DEFAULT_ORIGINS, directory=None):
    """An HTTP server for the bridge. `actions` has move(square), new_game() and resume()."""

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
            elif self.path == '/api/new_game':
                actions['new_game']()
            elif self.path == '/api/resume':
                actions['resume']()
            else:
                return self._reply(404, {'error': 'not found'})
            self._reply(200, {'ok': True})

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def main(args=None):
    import rclpy
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Empty, Int8, String

    rclpy.init(args=args)
    node = rclpy.create_node('web_bridge')
    port = node.declare_parameter('port', 8780).value
    host = node.declare_parameter('host', '0.0.0.0').value
    origins = tuple(node.declare_parameter('origins', list(DEFAULT_ORIGINS)).value)
    hub = Hub()

    # /game_state is latched by the game manager, so ask for the last one on starting up
    node.create_subscription(String, 'game_state', lambda m: hub.set_state(m.data),
                             QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(String, 'board_state', lambda m: hub.set_status(seen=m.data), 10)
    moves, new_games, resumes = (node.create_publisher(Int8, 'player_move', 10),
                                 node.create_publisher(Empty, 'new_game', 10),
                                 node.create_publisher(Empty, 'resume', 10))
    actions = {'move': lambda square: moves.publish(Int8(data=square)),
               'new_game': lambda: new_games.publish(Empty()),
               'resume': lambda: resumes.publish(Empty())}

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
