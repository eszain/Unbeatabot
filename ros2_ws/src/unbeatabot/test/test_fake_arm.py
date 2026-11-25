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
