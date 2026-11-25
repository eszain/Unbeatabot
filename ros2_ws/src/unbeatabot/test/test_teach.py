import pytest

from unbeatabot.board import load_yaml
from unbeatabot.teach import check, gripper_table, measure_gripper, save, settle, suggest_grasp, teach

CAL = {'square_size': 0.1,
       'corner_1': [0.3, -0.15, 0.0], 'corner_3': [0.3, 0.15, 0.0], 'corner_7': [0.6, -0.15, 0.0],
       'tray': [[0.2, 0.25, 0.0], [0.25, 0.25, 0.0]]}


def test_teach_records_each_point_and_keeps_skipped_ones():
    positions = iter([(0.31, -0.14, 0.01), (0.31, 0.16, 0.012),
                      (0.61, -0.14, 0.00904), (0.2, 0.3, 0.0)])
    # bad size, size in cm by mistake, real size, three corners, tray spot 1, skip tray spot 2
    answers = iter(['abc', '10', '0.101', '', '', '', '', 's'])
    cal = teach(CAL, lambda: next(positions), lambda prompt: next(answers))
    assert cal['square_size'] == 0.101
    assert cal['corner_3'] == [0.31, 0.16, 0.012]
    assert cal['corner_7'] == [0.61, -0.14, 0.009]           # rounded to 0.1 mm
    assert cal['tray'] == [[0.2, 0.3, 0.0], [0.25, 0.25, 0.0]]
    assert CAL['corner_1'] == [0.3, -0.15, 0.0]              # the input is not changed


def test_enter_keeps_the_square_size():
    cal = teach(CAL, lambda: (0.0, 0.0, 0.0), lambda prompt: 's' if 'fingertips' in prompt else '')
    assert cal == CAL


def test_check_catches_badly_taught_corners():
    assert check(CAL) == []
    assert len(check(dict(CAL, square_size=0.12))) == 2       # ruler and arm disagree
    assert any('degrees' in w for w in check(dict(CAL, corner_7=[0.6, 0.0, 0.0])))
    assert check(dict(CAL, corner_3=CAL['corner_1']))         # Enter pressed without moving the arm


def test_save_round_trips(tmp_path):
    path = tmp_path / 'calibration.yaml'
    save(CAL, path)
    assert load_yaml(path) == CAL
    assert path.read_text().startswith('# Board and tray positions')


class FakeClock:
    """time.monotonic and time.sleep for settle(), without waiting."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_settle_waits_for_the_fingers_to_stop():
    clock = FakeClock()
    # closes from 0 to 0.6 over 1 s, like fake_arm, then stays put
    value, seconds = settle(lambda: min(0.6, 0.6 * clock.now), clock, clock.sleep)
    assert value == pytest.approx(0.6)
    assert seconds == pytest.approx(1.0, abs=0.06)


def test_settle_gives_up_on_fingers_that_keep_creeping():
    clock = FakeClock()
    value, seconds = settle(lambda: 0.01 * clock.now, clock, clock.sleep, timeout=5.0)
    assert seconds is None
    assert value == pytest.approx(0.05, abs=0.001)


READINGS = {0.0: 0.01, 1.0: 0.95}       # empty gripper: fully open, fully closed
TOKENS = {'O': 0.55, 'X': 0.62}          # where the fingers stop on each token


def test_measure_gripper_opens_before_each_close_and_ends_open():
    commands, held = [], {'token': None}

    def set_gripper(value):
        commands.append(value)

    def read():
        empty = READINGS[commands[-1]]
        return min(empty, TOKENS[held['token']]) if held['token'] else empty

    def ask(prompt):
        held['token'] = 'O' if 'an O' in prompt else 'X' if 'an X' in prompt else None

    results = measure_gripper(set_gripper, read, ask, wait=lambda r: (r(), 0.8))
    assert commands == [0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0]
    assert results == {'fully open': (0.01, 0.8), 'fully closed': (0.95, 0.8),
                       'closed on an O': (0.55, 0.8), 'closed on an X': (0.62, 0.8)}


def test_missed_grasp_sits_between_a_held_token_and_an_empty_close():
    results = {'fully open': (0.01, 0.8), 'fully closed': (0.95, 0.9),
               'closed on an O': (0.55, 0.7), 'closed on an X': (0.62, 0.7)}
    values, warnings = suggest_grasp(results)
    assert values == {'gripper_open': 0.45, 'gripper_closed': 0.72, 'missed_grasp': 0.67}
    assert warnings == []
    # an empty close stops at gripper_closed, so it must read above missed_grasp; tokens below it
    assert max(0.55, 0.62) < values['missed_grasp'] < values['gripper_closed']
    assert gripper_table(results).splitlines()[0] == '| fully open (`0.0`) | 0.010 | 0.8 | |'


def test_suggest_grasp_warns_when_a_token_was_not_between_the_fingers():
    results = {'fully open': (0.01, 0.8), 'fully closed': (0.95, 0.9),
               'closed on an O': (0.55, 0.7), 'closed on an X': (0.94, None)}
    values, warnings = suggest_grasp(results)
    assert values['gripper_closed'] == 0.95
    assert len(warnings) == 1
    assert 'still moving' in gripper_table(results)
