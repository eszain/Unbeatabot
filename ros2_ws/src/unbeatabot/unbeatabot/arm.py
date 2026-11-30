"""Pick-and-place on the Kinova arm through the kinova_gen3 node's services.

Services used: /home, /set_tool, /get_tool, /set_gripper, /get_gripper
(kinova_gen3_interfaces). The real arm runs `kinova_gen3_node`; at home run
`ros2 run unbeatabot fake_arm`, which serves the same services.

The game manager only uses the methods below. Positions come from
config/calibration.yaml and grasp settings from config/grasp.yaml.

Two things about the real driver shape this code (docs/arm_tests.md): /set_tool blocks until
the arm stops but says True even when it aborted, so every move is checked with /get_tool;
and from the folded rest pose a Cartesian move is refused, so /home runs before the first move.
"""
import math
import os
import time

import rclpy
from ament_index_python.packages import get_package_share_directory
from kinova_gen3_interfaces.srv import GetGripper, GetTool, SetGripper, SetTool, Status
from rclpy.executors import SingleThreadedExecutor

from unbeatabot.board import load_yaml, square_centres
from unbeatabot.wrist import choose_yaw

REACHED = 0.01              # metres: /get_tool this close to the target counts as arrived
CALL_TIMEOUT = 60.0         # seconds: the slowest moves (a full wrist turn) take about 12


def _config_dir():
    try:
        return os.path.join(get_package_share_directory('unbeatabot'), 'config')
    except Exception:       # running from the source tree
        return os.path.join(os.path.dirname(__file__), '..', 'config')


class Arm:

    def __init__(self, config_dir=None):
        """Create a node with clients for the kinova_gen3 services and load the config."""
        config_dir = config_dir or _config_dir()
        cal = load_yaml(os.path.join(config_dir, 'calibration.yaml'))
        self.grasp = load_yaml(os.path.join(config_dir, 'grasp.yaml'))
        self.squares = square_centres(cal['corner_1'], cal['corner_3'], cal['corner_7'], cal['square_size'])
        self.tray = cal['tray']
        self.homed = False

        # Its own node and executor, so the game manager can call from its own node without deadlock.
        self.node = rclpy.create_node('unbeatabot_arm')
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(self.node)
        self.clients = {name: self.node.create_client(srv, name) for name, srv in
                        [('home', Status), ('set_tool', SetTool), ('get_tool', GetTool),
                         ('set_gripper', SetGripper), ('get_gripper', GetGripper)]}

    def _call(self, name, request):
        client = self.clients[name]
        if not client.wait_for_service(timeout_sec=5.0):
            raise RuntimeError(f'the /{name} service is not there: is the arm driver (or fake_arm) running?')
        future = client.call_async(request)
        self.executor.spin_until_future_complete(future, timeout_sec=CALL_TIMEOUT)
        if future.result() is None:
            raise RuntimeError(f'/{name} did not answer in {CALL_TIMEOUT:.0f} s')
        return future.result()

    def _tool(self):
        t = self._call('get_tool', GetTool.Request())
        return [t.x, t.y, t.z, t.theta_x, t.theta_y, t.theta_z]

    def _gripper(self):
        return self._call('get_gripper', GetGripper.Request()).value

    def gripper_value(self):
        """Finger position now (0 open, 1 closed)."""
        return self._gripper()

    def _home(self):
        if not self._call('home', Status.Request()).status:
            raise RuntimeError('/home failed')
        self.homed = True

    def _move(self, x, y, z, yaw):
        """Move the tool, pointing down, to (x, y, z) with this yaw. True if it got there."""
        if not self.homed:
            self._home()
        theta_x, theta_y = self.grasp['tool_orientation']
        self._call('set_tool', SetTool.Request(x=x, y=y, z=z, theta_x=theta_x, theta_y=theta_y, theta_z=yaw))
        return math.dist(self._tool()[:3], (x, y, z)) <= REACHED     # the driver says True even on an abort

    def _set_gripper(self, value):
        """Set the fingers and wait until they stop moving (a full stroke takes about 2 s)."""
        self._call('set_gripper', SetGripper.Request(value=value))
        last, steady, deadline = None, 0, time.monotonic() + 8.0
        while time.monotonic() < deadline and steady < 3:
            now = self._gripper()
            steady = steady + 1 if last is not None and abs(now - last) < 0.005 else 0
            last = now
            time.sleep(0.1)
        return last

    def _yaw(self, shape, x, y):
        """The tool yaw for this shape at (x, y): the one the wrist reaches with the least turn."""
        yaws = list(self.grasp[shape]['wrist_angles'])
        if len(yaws) == 1:                                  # round, so any quarter turn does as well
            yaws = [yaws[0] + 90.0 * k for k in range(4)]
        return choose_yaw(x, y, yaws)

    def grip_yaws(self, shape, angle):
        """Tool yaws that grip a `shape` token whose marker points `angle` degrees (from /spare_pieces).

        wrist_angles in grasp.yaml grip a token lying square to the arm. An X's marker has its edges
        along the cross's arms, so turning those angles by the marker's angle grips the X across its
        flat ends however it lies. An O is round: its wrist_angles do as they are.
        """
        yaws = list(self.grasp[shape]['wrist_angles'])
        if shape == 'X':
            yaws = [(yaw + angle + 180.0) % 360.0 - 180.0 for yaw in yaws]
        return yaws

    def can_pick_at(self, shape, x, y, angle=0.0):
        """True if the wrist can turn to grip a token here (the arm's reach is checked by moving)."""
        return choose_yaw(x, y, self.grip_yaws(shape, angle)) is not None

    def _down_and_up(self, shape, target, act, yaws=None):
        """Travel over target, go straight down, run act() at the bottom and come back up. Result of act()."""
        x, y, z = target
        yaw = self._yaw(shape, x, y) if yaws is None else choose_yaw(x, y, yaws)
        if yaw is None:
            return False
        grasp_z = z + self.grasp[shape]['grasp_height']
        for height in (self.grasp['travel_height'], self.grasp['approach_height'], None):
            if not self._move(x, y, grasp_z if height is None else z + height, yaw):
                return False
        result = act()
        # lift even when act() failed, so the arm is never left low over the board
        up = self._move(x, y, z + self.grasp['approach_height'], yaw) and self._move(x, y, z + self.grasp['travel_height'], yaw)
        return bool(result) and up

    def _grab(self):
        held = self._set_gripper(self.grasp['gripper_closed']) <= self.grasp['missed_grasp']
        if not held:
            self._set_gripper(self.grasp['gripper_open'])
        return held

    def pick(self, shape, spot):
        """Pick up the `shape` ('X' or 'O') token from tray spot `spot` (0-based).

        Approach straight down from approach_height, close, then check /get_gripper.
        If the fingers closed all the way (missed grasp), retry once.
        Return True when the token is held, False after the second miss.
        """
        return self._pick(shape, self.tray[spot])

    def pick_at(self, shape, x, y, z, angle=0.0):
        """Pick up the `shape` token standing at (x, y) on the table at height z, as the camera saw it
        (/spare_pieces), its marker pointing `angle` degrees. Same checks and retry as pick()."""
        return self._pick(shape, (x, y, z), self.grip_yaws(shape, angle))

    def _pick(self, shape, target, yaws=None):
        for _ in range(2):
            self._set_gripper(self.grasp['gripper_open'])
            if self._down_and_up(shape, target, self._grab, yaws):
                return True
        return False

    def place(self, shape, square):
        """Lower the held `shape` token onto `square` (1-9), open, and lift clear. Return True on success."""
        return self._down_and_up(shape, self.squares[square], lambda: self._set_gripper(self.grasp['gripper_open']) is not None)

    def park(self):
        """Move clear of the board so the player can reach over it."""
        self._home()
