"""Whole games over ROS topics: the game manager node driving Arm against fake_arm, in one process."""
import json
import os
import random
import threading
import time
from types import SimpleNamespace

import pytest

rclpy = pytest.importorskip('rclpy')  # skipped outside a ROS environment

from unbeatabot.game import EMPTY, legal_moves, winner  # noqa: E402
from unbeatabot.game_manager import State, _spin, create_node  # noqa: E402

CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config')
README_KEYS = {'board', 'player', 'robot', 'state', 'robot_target', 'message', 'result', 'score', 'first'}


def wait_until(condition, timeout=20.0):
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, 'timed out'
        time.sleep(0.01)


class Table:
    """The person's side of the game: sends the input topics and collects /game_state."""

    def __init__(self, node, game):
        from rclpy.qos import DurabilityPolicy, QoSProfile
        from std_msgs.msg import Empty, Int8, String

        self.node, self.game, self.states = node, game, []
        self.moves = node.create_publisher(Int8, 'player_move', 10)
        self.resumes = node.create_publisher(Empty, 'resume', 10)
        self.new_games = node.create_publisher(Empty, 'new_game', 10)
        self.camera = None
        latched = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        node.create_subscription(String, 'game_state', lambda m: self.states.append(json.loads(m.data)), latched)
        self._Empty, self._Int8, self._String = Empty, Int8, String

    def wait_for(self, matches):
        """The newest game state, once it satisfies matches(state)."""
        wait_until(lambda: self.states and matches(self.states[-1]))
        time.sleep(0.05)        # let the manager get back to listening
        return self.states[-1]

    def move(self, square):
        """Play a square and wait for the robot's reply or the end of the game."""
        self.moves.publish(self._Int8(data=square))
        return self.wait_for(lambda s: s['board'][square - 1] == self.game.player and
                             s['state'] in ('PLAYER_TURN', 'GAME_OVER'))

    def play_out(self, choose):
        state = self.wait_for(lambda s: s['state'] in ('PLAYER_TURN', 'GAME_OVER'))
        while state['state'] == 'PLAYER_TURN':
            state = self.move(choose(legal_moves(state['board'])))
        return state

    def new_game(self):
        self.new_games.publish(self._Empty())
        return self.wait_for(lambda s: s['state'] == 'PLAYER_TURN' and s['result'] is None)

    def resume(self):
        self.resumes.publish(self._Empty())

    def add_camera(self):
        self.camera = self.node.create_publisher(self._String, 'board_state', 10)
        wait_until(lambda: self.camera.get_subscription_count())

    def see(self, board):
        self.camera.publish(self._String(data=board))


@pytest.fixture(params=['X', 'O'])
def table(request, monkeypatch):
    """A running game for a person playing X, and again for O."""
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.parameter import Parameter

    from unbeatabot import arm as arm_module
    from unbeatabot import fake_arm

    # moves 50 times faster, and the fingers (which time_scale leaves alone) nearly at once
    monkeypatch.setattr(fake_arm, 'GRIPPER_SPEED', 50.0)
    monkeypatch.setattr(arm_module, 'time', SimpleNamespace(
        monotonic=time.monotonic, sleep=lambda seconds: time.sleep(seconds / 10)))

    rclpy.init(args=['--ros-args', '-p', f'player:={request.param}', '-p', 'camera_wait:=1.0'])
    fake = fake_arm.FakeArm()
    fake.set_parameters([Parameter('time_scale', value=0.02)])
    fake_executor, executor = SingleThreadedExecutor(), SingleThreadedExecutor()
    fake_executor.add_node(fake)
    threads = [threading.Thread(target=_spin, args=(fake_executor,), daemon=True)]
    nodes = [fake]
    try:
        arm = arm_module.Arm(CONFIG)
        node, game, play = create_node(arm)
        person = Table(rclpy.create_node('test_player'), game)
        nodes += [arm.node, node, person.node]
        executor.add_node(node)
        executor.add_node(person.node)
        threads += [threading.Thread(target=_spin, args=(executor,), daemon=True),
                    threading.Thread(target=play, daemon=True)]
        for thread in threads[:2]:
            thread.start()
        wait_until(lambda: all(p.get_subscription_count() for p in
                               (person.moves, person.resumes, person.new_games)))
        threads[2].start()
        yield person
    finally:
        rclpy.shutdown()
        for thread in threads:
            if thread.ident:
                thread.join(5.0)
        # Shutting ROS down leaves the nodes alive, and an old game's latched /game_state
        # would reach the next test.
        for each in nodes:
            each.destroy_node()


def test_the_robot_never_loses_over_many_scripted_games(table):
    choose = random.Random(4421).choice
    results = []
    for number in range(15):
        if number:
            table.new_game()
        state = table.play_out(choose)
        assert winner(state['board']) != state['player'], state['board']
        assert state['result'] == ('draw' if winner(state['board']) is None else 'robot')
        results.append(state['result'])
    assert state['score'] == {'player': 0, 'robot': results.count('robot'), 'draw': results.count('draw')}


def test_new_game_starts_a_clean_second_game_and_the_score_carries_over(table):
    state = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    table.new_games.publish(table._Empty())         # too early: ignored
    time.sleep(0.3)
    assert table.states[-1] == state

    first = table.play_out(min)
    second = table.new_game()
    robot_opens = second['robot'] == 'X'
    assert second['board'].count(EMPTY) == (8 if robot_opens else 9)
    assert second['result'] is None and second['score'] == first['score']
    assert table.game.spot == (1 if robot_opens else 0)     # the tray starts over
    last = table.play_out(max)
    assert sum(last['score'].values()) == 2


def test_every_game_state_message_has_the_readme_keys(table):
    table.play_out(min)
    table.new_game()
    table.play_out(max)
    assert len(table.states) > 20
    for state in table.states:
        assert set(state) == README_KEYS
        assert len(state['board']) == 9 and set(state['board']) <= {'X', 'O', EMPTY}
        assert {state['player'], state['robot']} == {'X', 'O'}
        assert state['state'] in State.__members__
        assert state['robot_target'] is None or 1 <= state['robot_target'] <= 9
        assert isinstance(state['message'], str) and state['message']
        assert state['result'] in (None, 'player', 'robot', 'draw')
        assert set(state['score']) == {'player', 'robot', 'draw'}


def test_a_screen_started_late_gets_the_current_state(table):
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import String

    current = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    late = []
    table.node.create_subscription(
        String, 'game_state', lambda m: late.append(json.loads(m.data)),
        QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    wait_until(lambda: late and late[-1] == current)


def test_a_whole_game_plays_from_the_board_alone(table):
    state = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    table.add_camera()
    real = list(state['board'])
    stop = threading.Event()

    def camera():       # the person's tokens only cover their square; the robot's land where it aims
        while not stop.wait(0.05):
            latest = table.states[-1]
            if latest['robot_target']:
                real[latest['robot_target'] - 1] = latest['robot']
            table.see(''.join(real))

    filming = threading.Thread(target=camera, daemon=True)
    filming.start()
    try:
        while state['state'] == 'PLAYER_TURN':
            square = legal_moves(state['board'])[0]
            real[square - 1] = '?'
            state = table.wait_for(lambda s: s['board'][square - 1] == s['player'] and
                                   s['state'] in ('PLAYER_TURN', 'GAME_OVER'))
    finally:
        stop.set()
        filming.join()
    assert state['state'] == 'GAME_OVER' and state['result'] != 'player'
    assert not any('HELP' in s['message'] for s in table.states)


def test_a_camera_that_disagrees_after_a_place_leads_to_place_help(table):
    before = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    table.add_camera()
    square = legal_moves(before['board'])[0]
    seen = before['board'][:square - 1] + before['player'] + before['board'][square:]
    stop = threading.Event()

    def camera():       # sees the person's move, but never the token the robot places
        while not stop.wait(0.05):
            table.see(seen)

    filming = threading.Thread(target=camera, daemon=True)
    filming.start()
    try:
        table.moves.publish(table._Int8(data=square))
        helped = table.wait_for(lambda s: s['state'] == 'PLACE_HELP')
        assert helped['board'] == seen and helped['robot_target']
        assert 'camera cannot see' in helped['message']
    finally:
        stop.set()
        filming.join()

    table.resume()                                  # the person says it is there
    state = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    assert state['board'][helped['robot_target'] - 1] == state['robot']


def test_a_camera_that_sees_a_moved_piece_leads_to_board_help(table):
    before = table.wait_for(lambda s: s['state'] == 'PLAYER_TURN')
    table.add_camera()
    square, elsewhere = legal_moves(before['board'])[:2]
    wrong = before['board'][:elsewhere - 1] + before['player'] + before['board'][elsewhere:]
    table.see(wrong)
    table.moves.publish(table._Int8(data=square))
    helped = table.wait_for(lambda s: s['state'] == 'BOARD_HELP')
    assert f'clear square {elsewhere}' in helped['message']
    assert f'put the {before["player"]} back on square {square}' in helped['message']
    assert helped['robot_target'] is None and helped['board'].count(EMPTY) == before['board'].count(EMPTY) - 1
