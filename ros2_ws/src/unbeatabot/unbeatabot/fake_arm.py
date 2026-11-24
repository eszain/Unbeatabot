"""Stand-in for the real arm's kinova_gen3 node, for working without the hardware.

Serves the same services and remembers the commanded tool pose and gripper value.
Like the real driver, /set_gripper returns at once and the fingers keep moving for
GRIPPER_SECONDS, so read /get_gripper only after they stop.
Run with `-p token_stop:=1.0` to simulate a missed grasp (fingers close all the way).
"""
import time

import rclpy
from rclpy.node import Node

from kinova_gen3_interfaces.srv import GetGripper, GetTool, SetGripper, SetTool, Status

GRIPPER_SECONDS = 1.0


class FakeArm(Node):

    def __init__(self):
        super().__init__('kinova_gen3_interface')
        # Closing on a token stops the fingers here; 1.0 means nothing was in the way.
        self.declare_parameter('token_stop', 0.6)
        self.pose = [0.3, 0.0, 0.3, 180.0, 0.0, 90.0]
        self._grip_from = self._grip_to = self._grip_start = 0.0
        self.create_service(Status, 'home', self._home)
        self.create_service(SetTool, 'set_tool', self._set_tool)
        self.create_service(GetTool, 'get_tool', self._get_tool)
        self.create_service(SetGripper, 'set_gripper', self._set_gripper)
        self.create_service(GetGripper, 'get_gripper', self._get_gripper)

    def _home(self, request, response):
        self.get_logger().info('home')
        response.status = True
        return response

    def _set_tool(self, request, response):
        self.pose = [request.x, request.y, request.z,
                     request.theta_x, request.theta_y, request.theta_z]
        self.get_logger().info('set_tool ' + ' '.join(f'{v:.3f}' for v in self.pose))
        response.status = True
        return response

    def _get_tool(self, request, response):
        (response.x, response.y, response.z,
         response.theta_x, response.theta_y, response.theta_z) = self.pose
        return response

    def gripper(self):
        """Finger position now, moving linearly from the last value to the commanded one."""
        t = min(1.0, (time.monotonic() - self._grip_start) / GRIPPER_SECONDS)
        return self._grip_from + t * (self._grip_to - self._grip_from)

    def _set_gripper(self, request, response):
        self._grip_from, self._grip_start = self.gripper(), time.monotonic()
        self._grip_to = min(request.value, self.get_parameter('token_stop').value)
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
