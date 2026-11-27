import time

import pytest

rclpy = pytest.importorskip('rclpy')  # skipped outside a ROS environment


def test_fake_arm_serves_kinova_services():
    from rclpy.executors import SingleThreadedExecutor
    from kinova_gen3_interfaces.srv import GetGripper, GetTool, SetGripper, SetTool
    from unbeatabot.fake_arm import FakeArm

    rclpy.init()
    try:
        arm, client = FakeArm(), rclpy.create_node('test_client')
        arm.set_parameters([rclpy.parameter.Parameter('time_scale', value=0.05)])   # moves 20 times faster
        executor = SingleThreadedExecutor()
        executor.add_node(arm)
        executor.add_node(client)

        def call(srv, name, **fields):
            cli = client.create_client(srv, name)
            assert cli.wait_for_service(timeout_sec=5.0)
            future = cli.call_async(srv.Request(**fields))
            executor.spin_until_future_complete(future, timeout_sec=5.0)
            return future.result()

        assert call(SetTool, 'set_tool', x=0.4, y=0.1, z=0.2,
                    theta_x=180.0, theta_y=0.0, theta_z=90.0).status
        assert call(GetTool, 'get_tool').x == pytest.approx(0.4)
        assert call(GetGripper, 'get_gripper').value == pytest.approx(-0.0008)  # as at power-on
        call(SetGripper, 'set_gripper', value=0.9)
        assert call(GetGripper, 'get_gripper').value < 0.5   # still closing, like the real driver
        time.sleep(1.5)                                      # 0.6 at 0.5 per second takes 1.2 s
        assert call(GetGripper, 'get_gripper').value == pytest.approx(0.6)  # stopped by the token
        call(SetGripper, 'set_gripper', value=0.0)
        time.sleep(1.5)
        assert call(GetGripper, 'get_gripper').value == pytest.approx(0.006)  # open rests above 0
    finally:
        rclpy.shutdown()


def test_finger_model_matches_the_arm():
    from unbeatabot.fake_arm import finger_position, finger_target

    assert finger_target(0.0, 1.0) == pytest.approx(0.006)   # fully open rests slightly above 0
    assert finger_target(1.0, 1.0) == pytest.approx(0.997)   # fully closed rests slightly below 1
    assert finger_target(0.5, 1.0) == 0.5
    assert finger_target(1.0, 0.6) == 0.6                    # a token is in the way
    # constant speed of 0.5 per second, so a full close takes about 2 s
    assert finger_position(0.006, 0.997, 1.0) == pytest.approx(0.506)
    assert finger_position(0.006, 0.997, 5.0) == pytest.approx(0.997)
    assert finger_position(0.997, 0.006, 1.0) == pytest.approx(0.497)
    assert finger_position(0.006, 0.5, 1.0) == pytest.approx(0.5)   # half the distance, half the time


def test_set_tool_timing_matches_the_arm():
    from unbeatabot.fake_arm import tool_move_seconds, tool_reachable

    here = [0.40, 0.00, 0.30, 180.0, 0.0, 180.0]

    def seconds(x, y, z, yaw=180.0):
        return tool_move_seconds(here, [x, y, z, 180.0, 0.0, yaw])

    # (seconds measured on the lab arm, move): 5 cm, 8 cm, 9.3 cm, and wrist turns of 30, 60 and 158.6 degrees
    for measured, took in [(0.93, seconds(0.45, 0.0, 0.30)), (1.24, seconds(0.40, 0.08, 0.30)),
                           (1.27, seconds(0.40, -0.093, 0.30)), (2.9, seconds(0.40, 0.0, 0.30, 150.0)),
                           (5.28, seconds(0.40, 0.0, 0.30, 120.0)), (12.2, seconds(0.40, 0.0, 0.30, 21.4))]:
        assert took == pytest.approx(measured, rel=0.15), (measured, took)
    assert seconds(0.40, 0.0, 0.30) == 0.0                  # already there
    # a move that is both far and a wrist turn takes the longer of the two
    assert seconds(0.45, 0.0, 0.30, 150.0) == pytest.approx(seconds(0.40, 0.0, 0.30, 150.0))
    assert tool_reachable(here) and tool_reachable([0.45, 0.10, 0.09])
    assert not tool_reachable([1.0, 0.0, 0.30])             # the target the real arm ignored


def test_set_tool_blocks_and_ignores_unreachable_targets():
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.parameter import Parameter
    from kinova_gen3_interfaces.srv import GetTool, SetTool, Status
    from unbeatabot.fake_arm import FakeArm, HOME_POSE, REST_POSE

    rclpy.init()
    try:
        arm, client = FakeArm(), rclpy.create_node('test_client')
        arm.set_parameters([Parameter('time_scale', value=0.05)])   # 20 times faster than the real arm
        executor = SingleThreadedExecutor()
        executor.add_node(arm)
        executor.add_node(client)

        def call(srv, name, **fields):
            cli = client.create_client(srv, name)
            assert cli.wait_for_service(timeout_sec=5.0)
            future = cli.call_async(srv.Request(**fields))
            executor.spin_until_future_complete(future, timeout_sec=10.0)
            return future.result()

        pose = lambda: [getattr(call(GetTool, 'get_tool'), k) for k in ('x', 'y', 'z', 'theta_x', 'theta_y', 'theta_z')]
        assert pose() == pytest.approx(REST_POSE)                # where the real arm starts
        assert call(Status, 'home').status
        assert pose() == pytest.approx(HOME_POSE)
        start = time.monotonic()
        assert call(SetTool, 'set_tool', x=0.40, y=0.0, z=0.30, theta_x=180.0, theta_y=0.0, theta_z=180.0).status
        assert time.monotonic() - start > 0.05                   # a real move takes time
        assert pose()[:3] == pytest.approx([0.40, 0.0, 0.30])
        # out of reach: still True, and the arm stays where it was
        assert call(SetTool, 'set_tool', x=1.0, y=0.0, z=0.30, theta_x=180.0, theta_y=0.0, theta_z=180.0).status
        assert pose()[:3] == pytest.approx([0.40, 0.0, 0.30])
    finally:
        rclpy.shutdown()

