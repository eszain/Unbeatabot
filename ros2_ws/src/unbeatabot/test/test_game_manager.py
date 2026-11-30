import threading
import time

import pytest

from unbeatabot.game import EMPTY, legal_moves, winner
from unbeatabot.game_manager import CameraBoard, GameManager, State, show
from unbeatabot.keyboard_input import parse_square, read_moves

README_KEYS = {'board', 'player', 'robot', 'state', 'robot_target', 'message', 'result', 'score', 'first'}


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


# The published game state

def published(player='X', **arm_results):
    """A started game and the list its snapshots are published to."""
    states = []
    game = GameManager(FakeArm(**arm_results), player, FakeLog(), publish=states.append)
    game.start()
    return game, states


def test_snapshots_have_the_readme_keys_and_follow_a_turn():
    game, states = published()
    assert states[-1] == {
        'board': EMPTY * 9, 'player': 'X', 'robot': 'O', 'state': 'PLAYER_TURN', 'robot_target': None,
        'message': 'Your turn (X): place your token, then enter its square.', 'result': None,
        'score': {'player': 0, 'robot': 0, 'draw': 0}, 'first': 'player'}
    del states[:]
    game.player_move(1)
    assert all(set(s) == README_KEYS for s in states)
    assert [(s['state'], s['board'], s['robot_target']) for s in states] == [
        ('ROBOT_TURN', 'X        ', None),
        ('ROBOT_TURN', 'X        ', 5),
        ('ROBOT_TURN', 'X   O    ', 5),
        ('PLAYER_TURN', 'X   O    ', None)]
    assert all(a != b for a, b in zip(states, states[1:]))      # only changes are sent


def test_rejected_moves_are_published_but_ignored_input_leaves_the_message_alone():
    game, states = published(picks=[False])
    game.player_move(0)
    assert 'does not exist' in states[-1]['message']
    game.player_move(1)
    asked = states[-1]
    assert asked['state'] == 'PICK_HELP' and asked['robot_target'] == 5
    assert asked['message'].startswith('HELP NEEDED') and '\n' not in asked['message']
    count = len(states)
    game.player_move(2)
    game.new_game()
    assert len(states) == count         # the screen keeps showing what to do


def test_result_and_score_are_published_when_a_game_ends():
    game, states = published()
    game.board = 'X X OO   '            # whatever X plays now, O wins on square 4 or 7
    game.player_move(7)
    last = states[-1]
    assert (last['state'], last['result'], last['robot_target']) == ('GAME_OVER', 'robot', None)
    assert last['score'] == {'player': 0, 'robot': 1, 'draw': 0}
    assert '/new_game' in last['message']
    assert states[0]['score']['robot'] == 0     # earlier snapshots are not changed afterwards


# Game after game

def finish(game):
    """Play the lowest free square until the game ends."""
    while game.state == State.PLAYER_TURN:
        assert game.player_move(legal_moves(game.board)[0])
    assert game.state == State.GAME_OVER


@pytest.mark.parametrize('player', ['X', 'O'])
def test_new_game_resets_the_board_and_tray_and_keeps_the_score(player):
    game = started(player)
    finish(game)
    first = dict(game.score)
    assert sum(first.values()) == 1
    game.arm.calls.clear()

    assert game.new_game()
    assert game.state == State.PLAYER_TURN and game.result is None and game.score == first
    assert game.arm.calls[0] == ('park',)
    if game.robot == 'X':
        assert game.arm.calls[1] == ('pick', 'X', 0)            # from the first tray spot again
        assert game.board.count(EMPTY) == 8
    else:
        assert game.arm.calls == [('park',)] and game.board == EMPTY * 9
    finish(game)
    assert sum(game.score.values()) == 2


@pytest.mark.parametrize('arm_results, state', [
    ({}, State.PLAYER_TURN), ({'picks': [False]}, State.PICK_HELP), ({'places': [False]}, State.PLACE_HELP)])
def test_new_game_during_a_game_is_ignored_with_a_reason(arm_results, state):
    game = started(**arm_results)
    game.player_move(1)
    board = game.board
    game.arm.calls.clear()
    assert not game.new_game()
    assert game.state == state and game.board == board and game.arm.calls == []
    assert 'Ignored /new_game: this game is not over yet' in game.log.text


# The token tray

class TrayArm(FakeArm):
    def __init__(self, spots):
        super().__init__()
        self.tray = [[0.2, -0.25, 0.0]] * spots


def test_a_short_tray_asks_for_a_refill_instead_of_picking_from_an_empty_spot():
    arm = TrayArm(2)
    game = GameManager(arm, 'O', FakeLog())
    game.start()                                    # robot X takes spot 1
    assert 'The tray has 2 spots' in game.log.text
    game.player_move(legal_moves(game.board)[0])    # spot 2
    arm.calls.clear()
    game.player_move(legal_moves(game.board)[0])
    assert game.state == State.PICK_HELP and arm.calls == [('park',)]
    assert 'Refill tray spots 1 to 2' in game.message

    arm.calls.clear()
    assert game.resume()
    assert arm.calls[0] == ('pick', 'X', 0)
    assert game.spot == 1 and game.state in (State.PLAYER_TURN, State.GAME_OVER)


@pytest.mark.parametrize('player, spots, short', [('X', 4, False), ('X', 3, True), ('O', 5, False), ('O', 4, True)])
def test_the_tray_is_checked_against_the_tokens_the_robot_can_need(player, spots, short):
    game = GameManager(TrayArm(spots), player, FakeLog())
    game.start()
    assert ('It will ask for a refill' in game.log.text) == short


def test_a_tray_with_no_spots_is_refused():
    with pytest.raises(ValueError, match='no tray spots'):
        GameManager(TrayArm(0))


# The camera

def test_camera_board_rejects_readings_that_are_not_boards():
    camera = CameraBoard()
    for bad in ['', 'X', 'X' * 10, 'x        ', '-' * 9, '#' * 9]:
        assert not camera.update(bad), bad
    assert camera.wait_for(lambda board: True, 0) is None
    assert camera.update('XO?      ')
    assert camera.wait_for(lambda board: True, 0) == 'XO?      '


def test_camera_board_can_wait_for_a_newer_reading():
    camera = CameraBoard()
    camera.update('X        ')
    mark = camera.mark()
    assert camera.wait_for(lambda board: True, 0.01, after=mark) is None
    timer = threading.Timer(0.05, camera.update, ['XO       '])
    timer.start()
    assert camera.wait_for(lambda board: board[1] == 'O', 5.0, after=mark) == 'XO       '
    timer.join()


class WatchedArm(FakeArm):
    """A FakeArm whose tokens land on a real board that a camera reports."""

    def __init__(self, camera, **results):
        super().__init__(**results)
        self.camera, self.real, self.lands_on = camera, EMPTY * 9, None

    def put(self, square, shape):
        """Change the real board; the camera reports it once it is still."""
        self.real = self.real[:square - 1] + shape + self.real[square:]
        self.camera.update(self.real)

    def place(self, shape, square):
        done = super().place(shape, square)
        if done:
            landed = square if self.lands_on is None else self.lands_on
            if landed:
                self.put(landed, shape)
        return done


def watched(player='X', reported=True, **arm_results):
    camera = CameraBoard()
    arm = WatchedArm(camera, **arm_results)
    if reported:
        camera.update(arm.real)
    game = GameManager(arm, player, FakeLog(), camera=camera, camera_wait=0.02)
    game.start()
    arm.calls.clear()
    return game, arm


def person(game, arm, square):
    """The person puts their token on the board and enters the square."""
    arm.put(square, game.player)
    return game.player_move(square)


def test_a_camera_that_agrees_changes_nothing():
    game, arm = watched()
    person(game, arm, 1)
    assert arm.calls == [('pick', 'O', 0), ('place', 'O', 5), ('park',)]
    assert game.board == arm.real == 'X   O    ' and game.state == State.PLAYER_TURN
    assert 'HELP' not in game.log.text and 'camera' not in game.log.text.lower()


@pytest.mark.parametrize('lands_on', [0, 9])       # nowhere to be seen, or on the wrong square
def test_a_token_the_camera_cannot_see_on_its_square_asks_for_help(lands_on):
    game, arm = watched()
    arm.lands_on = lands_on
    person(game, arm, 1)
    assert game.state == State.PLACE_HELP and game.board == 'X        '
    assert arm.calls == [('pick', 'O', 0), ('place', 'O', 5), ('park',)]    # parked once, before looking
    assert 'camera cannot see the O token on square 5' in game.message

    if lands_on:
        arm.put(lands_on, EMPTY)
    arm.put(5, 'O')                                 # the player moves it into place
    assert game.resume()
    assert game.board == 'X   O    ' and game.state == State.PLAYER_TURN and game.spot == 1
    assert not game._overruled


def test_resume_takes_the_players_word_when_the_camera_still_sees_no_token():
    game, arm = watched()
    arm.lands_on = 0
    person(game, arm, 1)
    assert game.resume()
    assert game.board == 'X   O    ' and game.state == State.PLAYER_TURN
    assert 'still cannot see a token on square 5' in game.log.text

    arm.lands_on = None
    person(game, arm, 2)                            # square 5 still reads empty: no second pause
    assert game.state == State.PLAYER_TURN and game.board.count('O') == 2


def test_a_token_read_as_the_other_shape_only_warns():
    game, arm = watched()
    arm.lands_on = 0
    arm.place = lambda shape, square: arm.put(square, 'X') or True      # the camera reads the O as an X
    person(game, arm, 1)
    assert game.state == State.PLAYER_TURN and 'reads the token on square 5 as X' in game.log.text
    del arm.place
    arm.lands_on = None
    person(game, arm, 2)
    assert game.state == State.PLAYER_TURN and 'reads square 5 as X' in game.log.text


@pytest.mark.parametrize('changes, asks', [
    ({9: 'X'}, 'clear square 9'),
    ({1: EMPTY}, 'put the X back on square 1'),
    ({1: EMPTY, 8: 'X'}, 'put the X back on square 1 and clear square 8'),
    ({7: '?', 9: '?'}, 'clear squares 7, 9'),
])
def test_a_changed_board_stops_the_game_before_the_robot_plans(changes, asks):
    game, arm = watched()
    person(game, arm, 1)
    arm.calls.clear()
    right = arm.real[:1] + 'X' + arm.real[2:]       # as it should be once the person plays 2
    for square, shape in changes.items():
        arm.put(square, shape)
    person(game, arm, 2)
    assert game.state == State.BOARD_HELP and arm.calls == []
    assert asks in game.message and game.snapshot()['robot_target'] is None
    assert not game.player_move(3) and not game.new_game()

    for square, shape in enumerate(right, start=1):
        arm.put(square, shape)                      # the player puts the board right
    assert game.resume()
    assert game.state == State.PLAYER_TURN and game.board.count('O') == 2
    assert not game._overruled


def test_resume_overrules_the_camera_until_the_game_ends():
    game, arm = watched()
    arm.put(9, 'X')                                 # something the camera keeps seeing on square 9
    person(game, arm, 1)
    assert game.state == State.BOARD_HELP
    assert game.resume()
    assert game.state == State.PLAYER_TURN and 'still disagrees about square 9' in game.log.text

    person(game, arm, 2)
    assert game.state == State.PLAYER_TURN          # square 9 does not stop the game again
    arm.put(1, EMPTY)                               # but a new difference does
    person(game, arm, legal_moves(arm.real)[-1])
    assert game.state == State.BOARD_HELP and 'square 1' in game.message
    assert 'square 9' not in game.message

    game.resume()
    finish_watched(game, arm)
    arm.real = EMPTY * 9
    arm.camera.update(arm.real)
    game.new_game()
    assert not game._overruled
    arm.put(9, 'X')
    person(game, arm, 1)
    assert game.state == State.BOARD_HELP


def finish_watched(game, arm):
    while game.state != State.GAME_OVER:
        if game.state == State.PLAYER_TURN:
            person(game, arm, legal_moves(game.board)[0])
        else:
            game.resume()


def test_a_board_not_cleared_before_the_robot_opens_is_caught():
    game, arm = watched('O')
    finish_watched(game, arm)
    arm.calls.clear()
    game.new_game()                                 # the old pieces are still there
    assert game.state == State.BOARD_HELP and arm.calls == [('park',)]


def test_the_camera_is_given_time_to_catch_up():
    camera = CameraBoard()
    camera.update(EMPTY * 9)
    game = GameManager(FakeArm(), 'X', FakeLog(), camera=camera, camera_wait=5.0)
    game.start()
    # the typed move arrives before the camera has seen the token, then the arm's own token
    seen = [threading.Timer(0.1, camera.update, ['X        ']), threading.Timer(0.3, camera.update, ['X   O    '])]
    for timer in seen:
        timer.start()
    game.player_move(1)
    for timer in seen:
        timer.join()
    assert game.state == State.PLAYER_TURN and 'HELP' not in game.log.text


def test_the_check_waits_for_the_first_reading_but_does_not_require_one():
    game, arm = watched('O', reported=False)
    assert 'has not reported the board yet' in game.log.text
    assert game.state == State.PLAYER_TURN


@pytest.mark.parametrize('player', ['X', 'O'])
def test_a_camera_that_stops_publishing_is_ignored(player):
    camera = CameraBoard(present=lambda: False)
    camera.update('XXXXXXXXX')
    game = GameManager(FakeArm(), player, FakeLog(), camera=camera, camera_wait=60.0)
    plain = GameManager(FakeArm(), player, FakeLog())
    for each in (game, plain):
        each.start()
        finish(each)
    assert game.arm.calls == plain.arm.calls and game.board == plain.board


# Covered squares ('?'): a hidden square marker means the square is occupied

def test_covered_squares_count_as_the_pieces_the_game_knows_about():
    game, arm = watched()
    arm.lands_on = 0
    arm.place = lambda shape, square: arm.put(square, '?') or True     # the token's marker is not read
    person(game, arm, 1)
    assert game.state == State.PLAYER_TURN and game.board == 'X   O    '
    del arm.place
    arm.lands_on = None
    arm.put(1, '?')                                 # nor the person's, from now on
    arm.put(2, '?')
    assert game.player_move(2)
    assert game.state == State.PLAYER_TURN and game.board.count('O') == 2
    assert 'HELP' not in game.log.text and 'reads' not in game.log.text


def test_something_covering_an_empty_square_stops_the_game_until_resume():
    game, arm = watched()
    arm.put(9, '?')
    person(game, arm, 1)
    assert game.state == State.BOARD_HELP and 'clear square 9' in game.message
    assert game.resume()
    assert game.state == State.PLAYER_TURN and 'still disagrees about square 9' in game.log.text


def test_a_hand_that_moves_away_in_time_does_not_stop_the_game():
    camera = CameraBoard()
    camera.update(EMPTY * 9)
    game = GameManager(FakeArm(), 'X', FakeLog(), camera=camera, camera_wait=5.0)
    game.start()
    camera.update('X  ??    ')                      # a hand over squares 4 and 5
    seen = [threading.Timer(0.1, camera.update, ['X        ']), threading.Timer(0.4, camera.update, ['X   ?    '])]
    for timer in seen:
        timer.start()
    game.player_move(1)
    for timer in seen:
        timer.join()
    assert game.state == State.PLAYER_TURN and 'HELP' not in game.log.text


def test_the_arm_over_the_square_is_not_taken_for_the_token():
    camera = CameraBoard()
    camera.update(EMPTY * 9)
    late = []

    class DroppingArm(FakeArm):
        """The camera sees the arm over the square; the token never lands, which shows once parked."""

        def place(self, shape, square):
            camera.update('X   ?    ')
            return super().place(shape, square)

        def park(self):
            super().park()
            if len(self.calls) > 1 and self.calls[-2][0] == 'place':
                late.append(threading.Timer(0.05, camera.update, ['X        ']))
                late[-1].start()

    game = GameManager(DroppingArm(), 'X', FakeLog(), camera=camera, camera_wait=0.5)
    game.start()
    camera.update('X        ')
    game.player_move(1)
    late[0].join()
    assert game.state == State.PLACE_HELP and game.board == 'X        '


# Moves read from the board

class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def watching(player='X', arm_type=WatchedArm, **settings):
    """A started game that reads the player's moves from the camera, with a clock the test moves."""
    camera = CameraBoard()
    arm = arm_type(camera)
    camera.update(arm.real)
    clock = Clock()
    game = GameManager(arm, player, FakeLog(), camera=camera, camera_wait=0.02, steady=1.5,
                       clock=clock, **settings)
    game.start()
    return game, arm, clock


def look(game, clock, seconds):
    """Look at the board now and again `seconds` later: what the second look returns."""
    game.seen_move()
    clock.now += seconds
    return game.seen_move()


@pytest.mark.parametrize('read_as, wait', [('X', 1.5), ('?', 3.0)])
def test_a_new_piece_that_stays_is_the_players_move(read_as, wait):
    game, arm, clock = watching()
    assert 'place your token on the board' in game.message
    arm.put(1, read_as)
    assert look(game, clock, wait - 0.1) is None
    clock.now += 0.1
    assert game.seen_move() == 1
    assert game.player_move(1) and game.board == 'X   O    '


def test_a_flickering_marker_does_not_restart_the_wait():
    game, arm, clock = watching()
    arm.put(1, '?')
    assert look(game, clock, 1.0) is None
    arm.put(1, 'X')                                 # read once
    game.seen_move()
    arm.put(1, '?')
    clock.now += 0.5
    assert game.seen_move() == 1


def test_a_square_covered_for_a_moment_is_not_a_move():
    game, arm, clock = watching()
    arm.put(1, '?')
    assert look(game, clock, 2.9) is None
    arm.put(1, EMPTY)
    game.seen_move()
    arm.put(2, '?')                                 # the wait starts again for another square
    assert look(game, clock, 2.9) is None
    assert game.state == State.PLAYER_TURN and game.board == EMPTY * 9


def test_two_new_squares_are_explained_and_not_played():
    game, arm, clock = watching()
    arm.put(4, '?')
    arm.put(5, '?')
    assert look(game, clock, 10.0) is None
    assert game.state == State.PLAYER_TURN and 'new pieces on squares 4, 5' in game.message
    arm.put(4, EMPTY)
    arm.put(5, EMPTY)
    assert look(game, clock, 0.1) is None
    assert game.message.startswith('Your turn')
    arm.put(5, 'X')
    assert look(game, clock, 1.5) == 5


@pytest.mark.parametrize('changes, asks', [
    ({1: EMPTY, 2: 'X'}, 'put the X back on square 1 and clear square 2'),    # moved
    ({5: EMPTY}, 'put the O back on square 5'),                              # removed
])
def test_a_moved_or_removed_piece_is_not_a_move(changes, asks):
    game, arm, clock = watching()
    arm.put(1, 'X')
    game.player_move(1)                             # the robot answers on 5
    for square, shape in changes.items():
        arm.put(square, shape)
    assert look(game, clock, 3.0) is None
    assert asks in game.message and game.state == State.PLAYER_TURN


def test_the_robots_shape_is_not_taken_as_the_players_move():
    game, arm, clock = watching()
    arm.put(1, 'O')
    assert look(game, clock, 60.0) is None
    assert 'reads an O on square 1' in game.message
    arm.put(1, '?')                                 # still that token, just not read for a moment
    assert look(game, clock, 60.0) is None
    arm.put(1, 'X')                                 # swapped for the right one
    assert look(game, clock, 1.4) is None
    clock.now += 0.1
    assert game.seen_move() == 1


def test_a_token_the_camera_misreads_can_still_be_entered():
    game, arm, clock = watching()
    arm.put(1, 'O')
    assert game.player_move(1) and game.board[0] == 'X'


def test_a_reading_from_before_the_turn_is_not_a_move():
    class LateArm(WatchedArm):
        """As the arm leaves, the camera's last picture still has something over square 9."""

        def park(self):
            super().park()
            if len(self.calls) > 1 and self.calls[-2][0] == 'place':
                self.camera.update(self.real[:8] + '?')

    game, arm, clock = watching(arm_type=LateArm)
    arm.put(1, 'X')
    game.player_move(1)
    assert game.state == State.PLAYER_TURN
    assert look(game, clock, 60.0) is None


def test_moves_are_not_read_when_switched_off_or_without_a_camera():
    game, arm, clock = watching(camera_moves=False)
    assert 'enter its square' in game.message
    arm.put(1, 'X')
    assert look(game, clock, 60.0) is None
    game, arm, clock = watching()
    arm.camera.present = lambda: False
    arm.put(1, 'X')
    assert look(game, clock, 60.0) is None
    plain = started()
    assert plain.seen_move() is None


@pytest.mark.parametrize('player', ['X', 'O'])
def test_a_whole_game_plays_from_covered_squares_alone(player):
    game, arm, clock = watching(player)
    while game.state == State.PLAYER_TURN:
        square = legal_moves(game.board)[0]
        arm.put(square, '?')
        assert look(game, clock, 3.0) == square
        game.player_move(square)
    assert game.state == State.GAME_OVER and winner(game.board) != player
    assert 'HELP' not in game.log.text


def test_the_board_has_to_be_empty_before_the_player_opens():
    camera = CameraBoard()
    arm = WatchedArm(camera)
    arm.put(9, '?')                                 # left over, or a marker that is misplaced
    clock = Clock()
    game = GameManager(arm, 'X', FakeLog(), camera=camera, camera_wait=0.02, clock=clock)
    game.start()
    assert game.state == State.BOARD_HELP and 'clear square 9' in game.message
    assert game.seen_move() is None and arm.calls == [('park',)]

    assert game.resume()                            # still the player's turn: the arm does not move
    assert game.state == State.PLAYER_TURN and arm.calls == [('park',)]
    camera.update(arm.real)
    assert look(game, clock, 60.0) is None          # the dismissed square is not read as a move
    arm.put(1, '?')
    assert look(game, clock, 3.0) == 1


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
    nodes = []
    try:
        arm = SlowArm()
        node, game, play = create_node(arm)
        threads.append(threading.Thread(target=play, daemon=True))
        assert node.get_parameter('player').type_ == Parameter.Type.STRING
        sender = rclpy.create_node('test_player')
        nodes += [node, sender]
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
        for each in nodes:
            each.destroy_node()
    assert not any(thread.is_alive() for thread in threads)      # play() ends with ROS


def test_arm_errors_end_play_instead_of_hanging_the_game():
    rclpy = pytest.importorskip('rclpy')
    from unbeatabot.game_manager import create_node

    class BrokenArm(FakeArm):
        def pick(self, shape, spot):
            raise RuntimeError('/set_tool did not answer')

    rclpy.init(args=['--ros-args', '-p', 'player:=O'])     # the robot moves first
    node = None
    try:
        node, game, play = create_node(BrokenArm())
        with pytest.raises(RuntimeError, match='did not answer'):
            play()
        assert game.board == EMPTY * 9
    finally:
        rclpy.shutdown()
        if node:
            node.destroy_node()


# Picking the pieces the camera sees off the board (/spare_pieces)

class SpareArm(FakeArm):
    """A FakeArm that also picks at a position, knows its squares, and can refuse a wrist angle."""

    def __init__(self, unreachable=(), **results):
        super().__init__(**results)
        self.squares = {s: (0.25 + 0.11 * ((s - 1) // 3), -0.11 + 0.11 * ((s - 1) % 3), -0.02) for s in range(1, 10)}
        self.unreachable = set(unreachable)

    def pick_at(self, shape, x, y, z, angle=0.0):
        self.calls.append(('pick_at', shape, x, y, z, angle))
        return self.picks.pop(0) if self.picks else True

    def can_pick_at(self, shape, x, y, angle=0.0):
        return (x, y) not in self.unreachable


def spare(piece_id, shape, x, y, angle=0.0):
    return {'id': piece_id, 'shape': shape, 'x': x, 'y': y, 'z': -0.02, 'angle': angle}


def spare_game(pieces, present=True, **arm):
    from unbeatabot.game_manager import SparePieces
    spares = SparePieces(lambda: present)
    spares.update(pieces)
    game = GameManager(SpareArm(**arm), 'X', FakeLog(), spares=spares)
    game.start()
    game.arm.calls.clear()
    return game, spares


def test_spare_pieces_takes_only_lists_of_pieces_and_goes_stale():
    from unbeatabot.game_manager import SparePieces
    now = [0.0]
    spares = SparePieces(max_age=2.0, clock=lambda: now[0])
    assert spares.fresh() is None
    assert not spares.update({'id': 1}) and not spares.update([{'id': 1, 'shape': 'O'}])
    assert spares.update([spare(31, 'O', 0.2, -0.26)])
    assert spares.fresh()[0]['id'] == 31
    now[0] = 2.5
    assert spares.fresh() is None


def test_the_robot_picks_the_spare_nearest_the_square_it_plays():
    far, near = spare(31, 'O', 0.20, -0.30), spare(32, 'O', 0.55, 0.20)
    game, _ = spare_game([far, near, spare(20, 'X', 0.50, 0.20)])
    assert game.player_move(1)
    target = game.arm.squares[game.target]
    picks = [c for c in game.arm.calls if c[0] in ('pick', 'pick_at')]
    best = min((far, near), key=lambda p: (p['x'] - target[0]) ** 2 + (p['y'] - target[1]) ** 2)
    assert picks == [('pick_at', 'O', best['x'], best['y'], -0.02, 0.0)]
    assert ('place', 'O', game.target) in game.arm.calls
    assert game.spot == 0                                   # the tray was not used
    assert game.state == State.PLAYER_TURN


def test_a_spare_the_wrist_cannot_grip_is_left():
    game, _ = spare_game([spare(31, 'O', 0.20, -0.30), spare(32, 'O', 0.30, 0.30)], unreachable=[(0.20, -0.30)])
    game.player_move(1)
    assert [c[2:4] for c in game.arm.calls if c[0] == 'pick_at'] == [(0.30, 0.30)]


def test_no_spare_in_view_asks_for_one_then_picks_it_on_resume():
    game, spares = spare_game([spare(20, 'X', 0.50, 0.20)])
    game.player_move(1)
    assert game.state == State.PICK_HELP and 'sees no O piece' in game.message
    assert not [c for c in game.arm.calls if c[0] in ('pick', 'pick_at')]
    spares.update([spare(33, 'O', 0.20, -0.26, 30.0)])
    assert game.resume()
    assert ('pick_at', 'O', 0.20, -0.26, -0.02, 30.0) in game.arm.calls
    assert game.state == State.PLAYER_TURN


def test_a_missed_spare_asks_for_help_and_tries_again():
    game, _ = spare_game([spare(31, 'O', 0.20, -0.26)], picks=[False])
    game.player_move(1)
    assert game.state == State.PICK_HELP and 'marker 31' in game.message
    assert game.resume()
    assert [c[0] for c in game.arm.calls].count('pick_at') == 2
    assert game.state == State.PLAYER_TURN


def test_without_a_spare_pieces_publisher_the_tray_is_used():
    game, _ = spare_game([spare(31, 'O', 0.20, -0.26)], present=False)
    game.player_move(1)
    assert ('pick', 'O', 0) in game.arm.calls and not [c for c in game.arm.calls if c[0] == 'pick_at']
    assert game.spot == 1


def test_with_spare_pieces_no_tray_spots_are_needed():
    from unbeatabot.game_manager import SparePieces
    arm = SpareArm()
    arm.tray = []
    GameManager(arm, 'X', FakeLog(), spares=SparePieces())           # no ValueError
    with pytest.raises(ValueError):
        GameManager(arm, 'X', FakeLog())
