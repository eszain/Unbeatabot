"""Read the player's moves from a camera and publish them on /player_move.

    ros2 run unbeatabot camera_input --ros-args -p player:=X -p camera:=0

The same message keyboard_input sends, so the game manager does not change. `camera` is a device
number (0 for /dev/video0 on the lab computers) or a stream URL, so a phone's IP camera works too.
`still` is how many seconds the board must be motionless before a move counts. Autofocus is
turned off after the first frame (a camera that keeps refocusing confuses the board search);
set -p lock_focus:=false to leave it on. The picture logic is in vision.py.
"""
import time


def open_camera(source):
    """A cv2.VideoCapture for a device number given as text or int, or for a URL or file."""
    import cv2

    return cv2.VideoCapture(int(source) if str(source).isdigit() else str(source))


def main(args=None):
    import cv2
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from std_msgs.msg import Int8

    from unbeatabot.vision import MoveWatcher

    rclpy.init(args=args)
    node = rclpy.create_node('camera_input')
    player = node.declare_parameter('player', 'X').value
    source = node.declare_parameter('camera', '0').value
    still = node.declare_parameter('still', 1.0).value
    lock_focus = node.declare_parameter('lock_focus', True).value
    camera = open_camera(source)
    if not camera.isOpened():
        node.get_logger().error(f'Cannot open camera {source!r}.')
        rclpy.shutdown()
        return
    publisher = node.create_publisher(Int8, 'player_move', 10)
    watcher = MoveWatcher(player, still)
    state = {'focus_locked': False, 'warned': False}

    def tick():
        ok, frame = camera.read()
        if not ok:
            if not state['warned']:
                node.get_logger().warning('No frame from the camera.')
                state['warned'] = True
            return
        state['warned'] = False
        if lock_focus and not state['focus_locked']:
            camera.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            state['focus_locked'] = True
        square = watcher.update(frame, time.monotonic())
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
