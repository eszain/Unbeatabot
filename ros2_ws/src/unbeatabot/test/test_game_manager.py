import threading
import time

import pytest

from unbeatabot.game import EMPTY, legal_moves, winner
from unbeatabot.game_manager import GameManager, State, show
from unbeatabot.keyboard_input import parse_square, read_moves


class FakeArm:
    """Records the calls. pick and place return the queued results, then True."""

    def __init__(self, picks=(), places=()):
        self.calls = []
        self.picks, self.places = list(picks), list(places)

    def pick(self, shape, spot):
        self.calls.append(('pick', shape, spot))
        return self.picks.pop(0) if self.picks else True

    def place(self, shape, square):
        self.calls.append(('place', shape, square))
        return self.places.pop(0) if self.places else True

    def park(self):
        self.calls.append(('park',))


class FakeLog:
    """Keeps the messages. (ROS's pytest plugins stop caplog from seeing them.)"""

    def __init__(self):
        self.text = ''

    def info(self, message):
        self.text += message + '\n'

    warning = info


def started(player='X', **arm_results):
    """A game that has started, with the arm's calls so far cleared."""
    game = GameManager(FakeArm(**arm_results), player, FakeLog())
    game.start()
    game.arm.calls.clear()
    return game


# Whole games

def _check_finished_game(game):
    assert winner(game.board) != game.player, f'the robot lost: {game.board!r}'
    placed = [call for call in game.arm.calls if call[0] == 'place']
    picked = [call for call in game.arm.calls if call[0] == 'pick']
    assert picked == [('pick', game.robot, spot) for spot in range(len(placed))]   # tray used in order
    assert {square for _, _, square in placed} == {i + 1 for i, c in enumerate(game.board) if c == game.robot}
    assert game.arm.calls[-1] == ('park',)


@pytest.mark.parametrize('player', ['X', 'O'])
def test_every_possible_game_finishes_and_the_robot_never_loses(player):
    finished = []

    def play(moves):
        game = GameManager(FakeArm(), player)
        game.start()
        for square in moves:
            assert game.player_move(square)
        if game.state == State.GAME_OVER:
            _check_finished_game(game)
            finished.append(game.board)
            return
        assert game.state == State.PLAYER_TURN
        for square in legal_moves(game.board):
            play(moves + [square])

    play([])
    assert finished


def test_x_player_moves_first_and_the_robot_replies():
    game = GameManager(FakeArm(), 'X')
    game.start()
    assert game.arm.calls == [('park',)]
    assert game.state == State.PLAYER_TURN and game.board == EMPTY * 9
    game.arm.calls.clear()
    assert game.player_move(1)
    assert game.arm.calls == [('pick', 'O', 0), ('place', 'O', 5), ('park',)]
    assert game.board == 'X   O    '


def test_robot_moves_first_when_the_player_is_o():
    game = GameManager(FakeArm(), 'O')
    game.start()
    assert game.robot == 'X'
    assert [call[0] for call in game.arm.calls] == ['park', 'pick', 'place', 'park']
    assert game.board.count('X') == 1 and game.state == State.PLAYER_TURN


def test_board_is_only_updated_after_place_succeeds():
    seen = []

    class WatchingArm(FakeArm):
        def place(self, shape, square):
            seen.append(game.board[square - 1])
            return super().place(shape, square)

        def park(self):
            seen.append(game.board.count('O'))
            super().park()

    game = GameManager(WatchingArm(), 'X')
    game.start()
    game.player_move(1)
    assert seen == [0, EMPTY, 1]    # park at start, square still empty during place, recorded before park


# Rejected input

@pytest.mark.parametrize('square', [0, 10, -1, 127])
def test_squares_that_do_not_exist_are_rejected(square):
    game = started()
    assert not game.player_move(square)
    assert game.board == EMPTY * 9 and game.arm.calls == []


def test_occupied_squares_are_rejected():
    game = started()
    game.player_move(1)
    board = game.board
    game.arm.calls.clear()
    assert not game.player_move(1)      # the player's own token
    assert not game.player_move(5)      # the robot's token
    assert game.board == board and game.arm.calls == [] and game.state == State.PLAYER_TURN


def test_moves_before_the_start_are_ignored():
    game = GameManager(FakeArm())
    assert not game.player_move(1)
    assert not game.resume()
    assert game.arm.calls == []


def test_starting_twice_does_nothing():
    game = started()
    game.start()
    assert game.arm.calls == []


def test_resume_is_ignored_when_no_help_was_asked_for():
    game = started()
    assert not game.resume()
    assert game.arm.calls == [] and game.state == State.PLAYER_TURN


@pytest.mark.parametrize('player', ['x', 'o'])
def test_player_shape_may_be_lower_case(player):
    assert GameManager(FakeArm(), player).player == player.upper()


@pytest.mark.parametrize('player', ['', 'Z', 'XO', 0])
def test_player_must_be_x_or_o(player):
    with pytest.raises(ValueError):
        GameManager(FakeArm(), player)


# Win and draw

def test_player_win_ends_the_game_before_the_robot_moves():
    game = started()
    game.board = 'XX OO    '            # the robot never allows this, so set it up by hand
    assert game.player_move(3)
    assert game.state == State.GAME_OVER and winner(game.board) == 'X'
    assert game.arm.calls == []


def test_robot_win_is_checked_after_it_parks():
    game = started()
    game.board = 'X X OO   '            # if X plays 7, O still wins on square 4
    game.player_move(7)
    assert game.arm.calls[-1] == ('park',)
    assert game.state == State.GAME_OVER
    assert 'the robot wins' in game.log.text


def test_draw_on_the_players_last_move_and_nothing_after_it():
    game = started()
    game.board = 'XOXXOOOX '
    assert game.player_move(9)
    assert game.state == State.GAME_OVER and game.arm.calls == []
    assert 'a draw' in game.log.text
    assert not game.player_move(9)
    assert not game.resume()


# Asking for help

def test_missed_pick_waits_for_resume_then_retries_the_same_spot():
    game = started(picks=[False, False, True])
    game.player_move(1)
    assert game.state == State.PICK_HELP
    assert game.arm.calls == [('pick', 'O', 0), ('park',)]     # parks so the player can reach in
    assert game.board == 'X        ' and game.spot == 0
    assert all(text in game.log.text for text in ['HELP NEEDED', 'tray spot 1', '/resume'])
    assert not game.player_move(2)                              # no moves while waiting
    assert game.board == 'X        '

    game.arm.calls.clear()
    assert game.resume()                                        # misses again, asks again
    assert game.state == State.PICK_HELP and game.board == 'X        '
    assert game.arm.calls == [('pick', 'O', 0), ('park',)]

    game.arm.calls.clear()
    assert game.resume()
    assert game.arm.calls == [('pick', 'O', 0), ('place', 'O', 5), ('park',)]
    assert game.board == 'X   O    ' and game.spot == 1 and game.state == State.PLAYER_TURN


def test_failed_place_waits_for_the_player_to_place_the_token():
    game = started(places=[False])
    game.player_move(1)
    assert game.state == State.PLACE_HELP
    assert game.arm.calls == [('pick', 'O', 0), ('place', 'O', 5), ('park',)]
    assert game.board == 'X        '                            # not recorded yet
    assert 'HELP NEEDED' in game.log.text and 'square 5' in game.log.text

    game.arm.calls.clear()
    assert game.resume()
    assert game.arm.calls == [('park',)]                        # never drives back onto the token
    assert game.board == 'X   O    ' and game.state == State.PLAYER_TURN

    game.arm.calls.clear()
    game.player_move(2)
    assert game.arm.calls[0] == ('pick', 'O', 1)                # that tray spot is used up


def test_placing_the_winning_token_by_hand_ends_the_game():
    game = started(places=[False])
    game.board = 'X X OO   '
    game.player_move(7)
    assert game.state == State.PLACE_HELP
    game.resume()
    assert game.state == State.GAME_OVER and winner(game.board) == 'O'


def test_robot_first_move_can_ask_for_help():
    game = GameManager(FakeArm(picks=[False]), 'O')
    game.start()
    assert game.state == State.PICK_HELP and game.board == EMPTY * 9
    game.resume()
    assert game.board.count('X') == 1 and game.state == State.PLAYER_TURN


def test_show_numbers_the_empty_squares():
    assert show('X   O    ') == ' X | 2 | 3\n---+---+---\n 4 | O | 6\n---+---+---\n 7 | 8 | 9'


# Keyboard input

def test_parse_square_accepts_only_1_to_9():
    assert [parse_square(str(n)) for n in range(1, 10)] == list(range(1, 10))
    assert parse_square(' 5 \n') == 5
    for text in ['', ' ', '0', '10', '-1', '+1', '05', '5.0', '1 2', 'a', 'five', '²', '١']:
        assert parse_square(text) is None, text


def test_read_moves_sends_only_valid_squares():
    answers = iter(['abc', '3', '', '12', '9'])

    def ask(prompt):
        try:
            return next(answers)
        except StopIteration:
            raise EOFError

    sent = []
    with pytest.raises(EOFError):
        read_moves(sent.append, ask)
    assert sent == [3, 9]


# The ROS node (skipped outside a ROS environment)

def _wait_until(condition, timeout=10.0):
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, 'timed out'
        time.sleep(0.02)


def test_node_plays_from_topics_and_drops_input_while_the_arm_moves():
    rclpy = pytest.importorskip('rclpy')
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.parameter import Parameter
    from std_msgs.msg import Empty, Int8

    from unbeatabot.game_manager import _spin, create_node

    class SlowArm(FakeArm):
        """The first place blocks until released, and fails."""

        def __init__(self):
            super().__init__(places=[False])
            self.moving, self.release = threading.Event(), threading.Event()

        def place(self, shape, square):
            self.moving.set()
            assert self.release.wait(10.0)
            return super().place(shape, square)

    rclpy.init(args=['--ros-args', '-p', 'player:=X'])
    executor = SingleThreadedExecutor()
    threads = [threading.Thread(target=_spin, args=(executor,), daemon=True)]
    try:
        arm = SlowArm()
        node, game, play = create_node(arm)
        threads.append(threading.Thread(target=play, daemon=True))
        assert node.get_parameter('player').type_ == Parameter.Type.STRING
        sender = rclpy.create_node('test_player')
        moves = sender.create_publisher(Int8, 'player_move', 10)
        resumes = sender.create_publisher(Empty, 'resume', 10)
        executor.add_node(node)
        for thread in threads:
            thread.start()
        _wait_until(lambda: moves.get_subscription_count() and resumes.get_subscription_count())
        _wait_until(lambda: game.state == State.PLAYER_TURN)
        time.sleep(0.2)

        moves.publish(Int8(data=1))
        assert arm.moving.wait(10.0)
        moves.publish(Int8(data=9))         # typed during the robot's turn
        resumes.publish(Empty())            # sent before help was asked for
        time.sleep(0.5)
        arm.release.set()
        _wait_until(lambda: game.state == State.PLACE_HELP)
        time.sleep(0.5)
        assert game.board == 'X        '    # neither was queued and applied afterwards

        resumes.publish(Empty())
        _wait_until(lambda: game.state == State.PLAYER_TURN)
        assert game.board == 'X   O    '
    finally:
        rclpy.shutdown()
        for thread in threads:
            if thread.ident:
                thread.join(5.0)
    assert not any(thread.is_alive() for thread in threads)      # play() ends with ROS


def test_arm_errors_end_play_instead_of_hanging_the_game():
    rclpy = pytest.importorskip('rclpy')
    from unbeatabot.game_manager import create_node

    class BrokenArm(FakeArm):
        def pick(self, shape, spot):
            raise RuntimeError('/set_tool did not answer')

    rclpy.init(args=['--ros-args', '-p', 'player:=O'])     # the robot moves first
    try:
        _, game, play = create_node(BrokenArm())
        with pytest.raises(RuntimeError, match='did not answer'):
            play()
        assert game.board == EMPTY * 9
    finally:
        rclpy.shutdown()
