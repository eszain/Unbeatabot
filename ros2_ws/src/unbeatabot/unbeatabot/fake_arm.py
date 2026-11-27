"""Stand-in for the real arm's kinova_gen3 node, for working without the hardware.

Serves the same services and remembers the commanded tool pose and gripper value.
Like the real driver, /set_gripper returns at once and the fingers keep moving at
GRIPPER_SPEED, so read /get_gripper only after they stop.
Run with `-p token_stop:=1.0` to simulate a missed grasp (fingers close all the way).

/set_tool takes as long as the real arm and blocks like the real driver does, and a target
the arm cannot reach returns status True without moving. Run with `-p time_scale:=0.01` to
make every move 100 times faster, for tests.

The gripper and move numbers were measured on the lab arm on 2026-11-25 (see docs/arm_tests.md).
"""
import math
import time

import rclpy
from rclpy.node import Node

from kinova_gen3_interfaces.srv import GetGripper, GetTool, SetGripper, SetTool, Status

GRIPPER_SPEED = 0.5     # /get_gripper units per second: a full close takes about 2 s
GRIPPER_POWER_ON = -0.0008
GRIPPER_OPEN = 0.006    # rest reading after /set_gripper 0.0, not exactly 0
GRIPPER_CLOSED = 0.997  # rest reading after /set_gripper 1.0, not exactly 1


# Where the arm is after power-up and after /home (read with /get_tool on the lab arm).
REST_POSE = [0.112, -0.062, 0.089, 14.0, 175.4, 79.2]
HOME_POSE = [0.439, 0.194, 0.448, 90.6, -1.0, 150.0]
HOME_SECONDS = 4.7      # from the rest pose

# /set_tool timing: a move takes the longer of the translation and the wrist turn.
TOOL_OVERHEAD, TOOL_SPEED = 0.62, 0.143     # seconds, then metres per second
WRIST_OVERHEAD, WRIST_SPEED = 1.0, 14.3     # seconds, then degrees per second
ABORT_SECONDS = 0.10    # an unreachable target comes back this fast, unmoved
REACH, SHOULDER_Z = 0.76, 0.13              # metres: the Gen3 Lite's reach and shoulder height


def tool_move_seconds(here, target):
    """How long /set_tool takes from pose `here` to `target`, each [x, y, z, theta_x, theta_y, theta_z].

    shortcut: theta_z is compared as sent, so asking for the same direction in the other
    (180, 0) / (0, 180) form counts as a 180 degree turn; use the same form for every move.
    """
    dist = math.dist(here[:3], target[:3])
    turn = abs((target[5] - here[5] + 180.0) % 360.0 - 180.0)
    seconds = [0.0]
    if dist > 0.001:
        seconds.append(TOOL_OVERHEAD + dist / TOOL_SPEED)
    if turn > 1.0:
        seconds.append(WRIST_OVERHEAD + turn / WRIST_SPEED)
    return max(seconds)


def tool_reachable(target):
    """False for a position beyond the arm's reach.

    shortcut: a plain sphere around the shoulder. The real arm also refuses some close-in
    poses and cannot reach every wrist yaw (it then turns the wrist to its limit and stops
    short, still returning True), which this does not model.
    """
    return math.dist((0.0, 0.0, SHOULDER_Z), target[:3]) <= REACH


def finger_target(command, token_stop):
    """Where the fingers come to rest after /set_gripper `command`."""
    return min(max(command, GRIPPER_OPEN), GRIPPER_CLOSED, token_stop)


def finger_position(start, target, elapsed):
    """Finger position `elapsed` seconds after they started moving from `start` towards `target`."""
    delta = target - start
    return start + math.copysign(min(abs(delta), GRIPPER_SPEED * elapsed), delta)


class FakeArm(Node):

    def __init__(self):
        super().__init__('kinova_gen3_interface')
        # Closing on a token stops the fingers here; 1.0 means nothing was in the way.
        self.declare_parameter('token_stop', 0.6)
        self.declare_parameter('time_scale', 1.0)   # 0.01 makes every move 100 times faster
        self.pose = list(REST_POSE)
        self._grip_from = self._grip_to = GRIPPER_POWER_ON
        self._grip_start = time.monotonic()
        self.create_service(Status, 'home', self._home)
        self.create_service(SetTool, 'set_tool', self._set_tool)
        self.create_service(GetTool, 'get_tool', self._get_tool)
        self.create_service(SetGripper, 'set_gripper', self._set_gripper)
        self.create_service(GetGripper, 'get_gripper', self._get_gripper)

    def _wait(self, seconds):
        """Block the way the real driver does while the arm moves."""
        time.sleep(seconds * self.get_parameter('time_scale').value)

    def _home(self, request, response):
        self.get_logger().info('home')
        self._wait(HOME_SECONDS)
        self.pose = list(HOME_POSE)
        response.status = True
        return response

    def _set_tool(self, request, response):
        target = [request.x, request.y, request.z,
                  request.theta_x, request.theta_y, request.theta_z]
        response.status = True      # the real driver says True even when the arm aborts
        if not tool_reachable(target):
            self.get_logger().info('set_tool ' + ' '.join(f'{v:.3f}' for v in target) + ': out of reach, not moved')
            self._wait(ABORT_SECONDS)
            return response
        self._wait(tool_move_seconds(self.pose, target))
        self.pose = target
        self.get_logger().info('set_tool ' + ' '.join(f'{v:.3f}' for v in self.pose))
        return response

    def _get_tool(self, request, response):
        (response.x, response.y, response.z,
         response.theta_x, response.theta_y, response.theta_z) = self.pose
        return response

    def gripper(self):
        """Finger position now."""
        return finger_position(self._grip_from, self._grip_to, time.monotonic() - self._grip_start)

    def _set_gripper(self, request, response):
        self._grip_from, self._grip_start = self.gripper(), time.monotonic()
        self._grip_to = finger_target(request.value, self.get_parameter('token_stop').value)
        self.get_logger().info(f'set_gripper {request.value:.2f}, fingers stop at {self._grip_to:.2f}')
        response.status = True
        return response

    def _get_gripper(self, request, response):
        response.value = self.gripper()
        return response


def main(args=None):
    rclpy.init(args=args)
    node = FakeArm()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
