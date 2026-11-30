import os

import pytest

rclpy = pytest.importorskip('rclpy')  # skipped outside a ROS environment

CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config')


@pytest.fixture
def rig():
    """A FakeArm and an Arm in one process. Arm._call spins its own executor, so the fake is spun on a thread."""
    import threading
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.parameter import Parameter
    from unbeatabot.arm import Arm
    from unbeatabot.fake_arm import FakeArm

    rclpy.init()
    fake = FakeArm()
    fake.set_parameters([Parameter('time_scale', value=0.02)])      # moves 50 times faster
    executor = SingleThreadedExecutor()
    executor.add_node(fake)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    arm = Arm(CONFIG)
    yield arm, fake
    executor.shutdown()
    thread.join(timeout=5)
    rclpy.shutdown()


def test_pick_and_place_ends_over_the_square_with_the_gripper_open(rig):
    arm, fake = rig
    arm.park()
    assert arm.pick('X', 0)
    assert arm.gripper_value() > 0.5                    # the fingers are holding the fake token
    assert arm.place('X', 5)
    x, y, z = arm.squares[5]
    assert fake.pose[:2] == pytest.approx([x, y], abs=1e-6)
    assert fake.pose[2] == pytest.approx(z + arm.grasp['travel_height'])   # lifted clear
    assert fake.gripper() == pytest.approx(arm.grasp["gripper_open"], abs=0.01)                         # let go


def test_an_x_takes_the_angle_the_wrist_turns_least_to(rig):
    from unbeatabot.wrist import wrist_angle
    arm, fake = rig
    arm.park()
    assert arm.pick('X', 0)
    x, y, _ = arm.tray[0]
    yaw = fake.pose[5]
    assert yaw in arm.grasp['X']['wrist_angles']
    assert abs(wrist_angle(x, y, yaw)) == min(abs(wrist_angle(x, y, a)) for a in arm.grasp['X']['wrist_angles'])


def test_two_missed_grasps_return_false_and_leave_the_gripper_open(rig):
    from rclpy.parameter import Parameter
    arm, fake = rig
    fake.set_parameters([Parameter('token_stop', value=1.0)])      # nothing stops the fingers
    arm.park()
    assert not arm.pick('O', 1)
    assert fake.gripper() == pytest.approx(arm.grasp["gripper_open"], abs=0.01)
    assert fake.pose[2] == pytest.approx(arm.tray[1][2] + arm.grasp['travel_height'])


def test_a_move_the_arm_ignores_is_reported_not_assumed(rig):
    arm, _ = rig
    arm.park()
    arm.squares[5] = (1.5, 0.0, 0.0)                    # far out of reach: the fake does nothing, says True
    assert not arm.place('X', 5)


def test_pick_at_turns_the_wrist_to_the_x_it_sees(rig):
    arm, fake = rig
    arm.park()
    x, y, z = arm.tray[0]
    assert arm.pick_at('X', x, y, z, 20.0)
    turned = [(a + 20.0 + 180.0) % 360.0 - 180.0 for a in arm.grasp['X']['wrist_angles']]
    assert fake.pose[5] in turned
    assert fake.pose[:2] == pytest.approx([x, y], abs=1e-6)
    assert arm.can_pick_at('X', x, y, 20.0)
