import pytest

from unbeatabot.wrist import WRIST_LIMIT, base_angle, choose_yaw, reachable, wrist_angle

X_ANGLES = [45.0, 135.0, -135.0, -45.0]

# Joint 6 the arm's own inverse kinematics gave for each X angle (docs/arm_tests.md), 2026-11-27.
FROM_ARM_IK = {
    (0.111, -0.062): [137.61, 47.61, -42.39, -132.39],
    (0.30, 0.00): [147.90, 57.90, -32.10, -122.10],
    (0.40, -0.12): [127.53, 37.53, -52.47, -142.47],
    (0.30, 0.25): [None, 94.68, 4.68, -85.32],          # 45 degrees needs more than the wrist has
    (0.45, 0.10): [None, 65.89, -24.11, -114.11],
}


@pytest.mark.parametrize('spot', FROM_ARM_IK)
def test_wrist_angle_matches_the_arms_inverse_kinematics(spot):
    for yaw, expected in zip(X_ANGLES, FROM_ARM_IK[spot]):
        if expected is None:
            assert not reachable(*spot, yaw)
        else:
            assert wrist_angle(*spot, yaw) == pytest.approx(expected, abs=0.1)
            assert reachable(*spot, yaw)


def test_wrist_angle_matches_what_the_arm_did_when_driven():
    # (0.40, 0, 0.30) through /set_tool: joint 6 read 9.665 at yaw 180, 39.65 at 150, -20.4 at -150
    for yaw, joint6 in [(180.0, 9.665), (150.0, 39.65), (-150.0, -20.4)]:
        assert wrist_angle(0.40, 0.0, yaw) == pytest.approx(joint6, abs=0.1)
    # at (0.111, -0.062, 0.09) the wrist reached both ends: +147.7 and -147.7
    assert wrist_angle(0.111, -0.062, 34.95) == pytest.approx(147.7, abs=0.1)
    assert wrist_angle(0.111, -0.062, -29.65) == pytest.approx(-147.7, abs=0.1)
    # a yaw past the limit: the arm stopped at -148.97 about 21 degrees short of yaw 0 at (0.40, 0)
    assert not reachable(0.40, 0.0, 0.0)
    assert wrist_angle(0.40, 0.0, 0.0) == pytest.approx(-170.4, abs=0.1)
    assert wrist_angle(0.40, 0.0, -21.3 + 360.0) == pytest.approx(-WRIST_LIMIT, abs=0.2)


def test_base_angle_follows_the_shoulder_offset():
    assert base_angle(0.40, 0.0) == pytest.approx(9.64, abs=0.05)       # the arm read 9.63
    assert base_angle(0.30, 0.25) == pytest.approx(49.68, abs=0.05)     # and 49.68 here
    assert base_angle(0.40, -0.12) == pytest.approx(-7.47, abs=0.05)
    with pytest.raises(ValueError):
        base_angle(0.05, 0.0)                                           # inside the shoulder offset


def test_the_unreachable_gap_is_about_sixty_degrees_wide_and_moves_with_the_spot():
    def gap(x, y):
        return [yaw for yaw in range(-180, 180) if not reachable(x, y, float(yaw))]
    for spot in [(0.30, 0.0), (0.40, -0.12), (0.30, 0.25)]:
        g = gap(*spot)
        assert 58 <= len(g) <= 64 and g == list(range(g[0], g[0] + len(g)))    # one block
    assert gap(0.30, 0.0)[0] != gap(0.30, 0.25)[0]


def test_choose_yaw_takes_the_x_angle_with_the_most_room():
    assert choose_yaw(0.30, 0.0, X_ANGLES) == -135.0           # joint 6 at -32.1, the smallest turn
    assert choose_yaw(0.30, 0.25, X_ANGLES) == -135.0          # 45 is out, -135 turns only 4.7 degrees
    assert choose_yaw(0.30, 0.0, [0.0]) is None                # a single yaw inside the gap
    # with a 5 degree margin an angle 3 degrees inside the limit is refused
    inside = 180.0 + base_angle(0.30, 0.0) - (WRIST_LIMIT - 3.0)
    assert reachable(0.30, 0.0, inside) and choose_yaw(0.30, 0.0, [inside]) is None
    assert choose_yaw(0.30, 0.0, [inside], margin=0.0) == inside


def test_every_x_angle_set_has_a_reachable_choice_across_the_workspace():
    for x in [0.15 + 0.05 * i for i in range(8)]:
        for y in [-0.25 + 0.05 * j for j in range(11)]:
            for offset in range(0, 90, 15):                    # the X angles for any board turn
                yaws = [offset + 90.0 * k for k in range(4)]
                assert choose_yaw(x, y, yaws) is not None, (x, y, offset)
