"""Read the player's moves from a camera and publish them on /player_move.

    ros2 run unbeatabot camera_input --ros-args -p player:=X -p camera:=0

The same message keyboard_input sends, so the game manager does not change. `camera` is a device
number (0 for /dev/video0 on the lab computers) or a stream URL, so a phone's IP camera works too.
`still` is how many seconds the board must be motionless before a move counts.

It also publishes the whole board on /board_state (std_msgs/msg/String, 9 characters: 'X', 'O' or
' ' for squares 1 to 9) each time the settled board changes, so the game manager can check the
robot's placements. The topic is latched, so a node that starts later still gets the last board.
When a change is not a legal move (two or more new pieces, a piece that disappeared or changed
shape, a new piece on an occupied square) nothing is published on /player_move and one line in
the log says why.

Start it with the board empty and in view: the board is found on the first frame and kept.
The focus is fixed (`focus`, default 15, sharp for the LifeCam Studio on its tripod over the lab
board). Its autofocus hunts on the plain white board and drifts out of focus, so -1, which keeps
autofocus, is not recommended. The picture logic is in vision.py.
"""
import time


def open_camera(source, focus=-1):
    """A cv2.VideoCapture for a device number given as text or int, or for a URL or file.

    A device is asked for 1280x720 and, if focus is not -1, a fixed focus with autofocus off.
    """
    import cv2

    if not str(source).isdigit():
        return cv2.VideoCapture(str(source))
    camera = cv2.VideoCapture(int(source))
    # Compressed frames: uncompressed 720p can be too much for the USB port and comes out black.
    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    if focus >= 0:
        camera.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        camera.set(cv2.CAP_PROP_FOCUS, focus)
    return camera


def main(args=None):
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Int8, String

    from unbeatabot.vision import MoveWatcher

    rclpy.init(args=args)
    node = rclpy.create_node('camera_input')
    player = node.declare_parameter('player', 'X').value
    source = node.declare_parameter('camera', '0').value
    still = node.declare_parameter('still', 1.0).value
    focus = node.declare_parameter('focus', 15).value
    camera = open_camera(source, focus)
    if not camera.isOpened():
        node.get_logger().error(f'Cannot open camera {source!r}.')
        rclpy.shutdown()
        return
    publisher = node.create_publisher(Int8, 'player_move', 10)
    board_publisher = node.create_publisher(String, 'board_state', QoSProfile(
        depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    watcher = MoveWatcher(player, still)
    state = {'warned': False, 'board': None}

    def tick():
        ok, frame = camera.read()
        if not ok:
            if not state['warned']:
                node.get_logger().warning('No frame from the camera.')
                state['warned'] = True
            return
        state['warned'] = False
        found = watcher.corners is not None
        square = watcher.update(frame, time.monotonic())
        if not found and watcher.corners is not None:
            node.get_logger().info('Found the board at ' + ', '.join(f'({x:.0f}, {y:.0f})' for x, y in watcher.corners))
        if watcher.message:                         # a change that is not a legal move, or a new game
            node.get_logger().warning(watcher.message)
        if watcher.board is not None and watcher.board != state['board']:
            state['board'] = watcher.board
            board_publisher.publish(String(data=watcher.board))
            node.get_logger().info(f'Board: [{watcher.board}]')
        if square is not None:
            node.get_logger().info(f'Saw {player} on square {square}.')
            publisher.publish(Int8(data=square))

    node.create_timer(0.1, tick)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        camera.release()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()