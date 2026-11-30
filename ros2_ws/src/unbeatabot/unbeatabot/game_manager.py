"""Run games: wait for the player's moves, choose the robot's replies and move the arm.

    ros2 run unbeatabot game_manager --ros-args -p player:=O -p first:=robot

`player` is the person's shape (X or O, default X). `first` says who moves first: `ask`
(the default: before every game, wait for /first_player, which the game screen sends from
its two buttons), `player` or `robot`.

    /first_player std_msgs/msg/String  in   before a game: 'player' or 'robot' moves first
    /player_move  std_msgs/msg/Int8    in   the player's move, square 1-9
    /resume       std_msgs/msg/Empty   in   carry on after a HELP NEEDED message
    /new_game     std_msgs/msg/Empty   in   after a game: start the next one, board cleared
    /board_state  std_msgs/msg/String  in   optional: the 9 squares as the camera sees them
    /spare_pieces std_msgs/msg/String  in   optional: the robot's pieces standing off the board (JSON)
    /game_state   std_msgs/msg/String  out  JSON (see README), sent on every change

While something publishes /board_state, the camera is checked against the game's record
before the robot plans a move, and the robot's token has to show up on its square after it
is placed. The camera gets `camera_wait` seconds (default 5.0) to agree. If it still does
not, the game asks for help; /resume then takes the player's word over the camera's.

The camera checks only need to know which squares are occupied. A reading is 9 characters:
'X', 'O', ' ' for empty, or '?' for a square that is covered but whose shape was not read
(with markers: the square's own marker is hidden and no token marker is seen). '?' counts
as occupied.

The player's move can come from the camera too, with no /player_move: on the player's turn,
one newly occupied square, every other square as recorded, that stays so for `camera_steady`
seconds (default 1.5; twice that for a '?', which a hand could also cause) is their move.
`camera_moves:=false` turns this off. Before each game the camera has to see an empty board.

While something publishes /spare_pieces (marker_input with a marker calibration), the robot
takes its pieces from wherever the camera sees them standing off the board, the reachable one
nearest the square it is playing, instead of from the tray spots in calibration.yaml. Each is
picked with the wrist turned to the piece (arm.pick_at). If none is in view and reachable, the
game asks for one to be put down beside the board.

GameManager is plain Python and takes the arm and camera as arguments. ROS is only imported
inside the functions that need it, so the game can be tested without it.
"""
import json
import logging
import queue
import signal
import threading
import time
from enum import Enum, auto

from unbeatabot.game import EMPTY, best_move, is_draw, legal_moves, other, winner

RESUME_COMMAND = 'ros2 topic pub --once /resume std_msgs/msg/Empty'
FIRST_COMMAND = 'ros2 topic pub --once /first_player std_msgs/msg/String "{data: player}"   (or robot)'
FIRSTS = ('ask', 'player', 'robot')
NEW_GAME_COMMAND = 'ros2 topic pub --once /new_game std_msgs/msg/Empty'
TOKENS = {True: 5, False: 4}    # the most tokens the robot can need in one game, by whether it moves first
CAMERA_WAIT = 5.0               # seconds
SETTLE = 2.0                    # seconds the camera gets to look again once the arm has parked
STEADY = 1.5                    # seconds a new piece of the player's shape must stay to be their move
SPARE_AGE = 2.0                 # seconds a /spare_pieces reading stays usable
COVERED = '?'                   # in a camera reading: occupied, shape unknown


class State(Enum):
    SETUP = auto()          # a game is about to start
    CHOOSE_FIRST = auto()   # waiting for /first_player: who moves first
    PLAYER_TURN = auto()    # waiting for /player_move
    ROBOT_TURN = auto()     # the robot is choosing or making its move
    PICK_HELP = auto()      # waiting for /resume to try the pick again, or after a tray refill
    PLACE_HELP = auto()     # waiting for /resume once the robot's token is on its square
    BOARD_HELP = auto()     # waiting for /resume once the real board matches the game's
    GAME_OVER = auto()      # waiting for /new_game


HELP_STATES = (State.PICK_HELP, State.PLACE_HELP, State.BOARD_HELP)


def show(board):
    """The board as three rows, with the square number on each empty square."""
    cells = [str(i + 1) if cell == EMPTY else cell for i, cell in enumerate(board)]
    return '\n---+---+---\n'.join(' ' + ' | '.join(cells[row:row + 3]) for row in (0, 3, 6))


class CameraBoard:
    """The newest board the camera has reported.

    update() and wait_for() are meant to run on different threads. `present` says whether
    anything is publishing the board at the moment.
    """

    def __init__(self, present=lambda: True):
        self.present = present
        self._board, self._count = None, 0
        self._changed = threading.Condition()

    def update(self, board):
        """Take a new reading. Return False if it is not a 9-square board."""
        if len(board) != 9 or set(board) - {'X', 'O', EMPTY, COVERED}:
            return False
        with self._changed:
            self._board = board
            self._count += 1
            self._changed.notify_all()
        return True

    def mark(self):
        """Pass this to wait_for(after=...) to count only readings that arrive from now on."""
        with self._changed:
            return self._count

    def wait_for(self, accept, timeout, after=None):
        """Wait until the newest reading satisfies accept(board), at most `timeout` seconds.

        Return the newest reading, accepted or not, or None if there is none (since `after`).
        """
        def newest():
            return self._board if after is None or self._count > after else None

        with self._changed:
            self._changed.wait_for(lambda: newest() is not None and accept(newest()), timeout)
            return newest()


class SparePieces:
    """The newest list of the pieces the camera sees standing off the board (/spare_pieces).

    update() takes the list of {id, shape, x, y, z, angle} dicts; fresh() gives it while it is at
    most `max_age` seconds old, else None. `present` says whether anything is publishing it.
    """

    KEYS = ('id', 'shape', 'x', 'y', 'z', 'angle')

    def __init__(self, present=lambda: True, max_age=SPARE_AGE, clock=time.monotonic):
        self.present, self.max_age, self.clock = present, max_age, clock
        self._pieces, self._at = None, None
        self._homes = {}
        self._lock = threading.Lock()

    def update(self, pieces):
        """Take a new list. Return False if it is not a list of pieces."""
        if not isinstance(pieces, list) or not all(
                isinstance(p, dict) and all(k in p for k in self.KEYS) and p['shape'] in ('X', 'O') for p in pieces):
            return False
        with self._lock:
            self._pieces, self._at = [dict(p) for p in pieces], self.clock()
            for p in self._pieces:
                self._homes.setdefault(p['id'], dict(p))
        return True

    def fresh(self):
        with self._lock:
            if self._at is None or self.clock() - self._at > self.max_age:
                return None
            return list(self._pieces)

    def home_of(self, piece_id):
        """The first off-board pose seen for this marker ID, or None if never seen off-board."""
        with self._lock:
            home = self._homes.get(piece_id)
            return dict(home) if home is not None else None


class GameManager:
    """The turn loop, game after game.

    Call start() once, then player_move(), resume() and new_game() as they arrive. Each call
    returns when the game needs the next input, so it blocks while the arm is moving.

    publish(snapshot()) is called whenever the state, board or message changes. `camera` is
    a CameraBoard, or None to play without one.
    """

    def __init__(self, arm, player='X', log=None, publish=None, camera=None, camera_wait=CAMERA_WAIT,
                 camera_moves=True, steady=STEADY, clock=time.monotonic, spares=None, board_pieces=None,
                 first=None):
        player = str(player).upper()
        if player not in ('X', 'O'):
            raise ValueError(f'player must be X or O, not {player!r}')
        # None keeps the classic rule, X moves first
        first = ('player' if player == 'X' else 'robot') if first is None else str(first).lower()
        if first not in FIRSTS:
            raise ValueError(f'first must be one of {FIRSTS}, not {first!r}')
        self.first = first
        self.arm = arm
        self.player, self.robot = player, other(player)
        self.log = log or logging.getLogger(__name__)
        self.publish = publish or (lambda snapshot: None)
        self.camera, self.camera_wait = camera, camera_wait
        self.camera_moves, self.steady, self.clock = camera_moves, steady, clock
        self.spares = spares
        self.board_pieces = board_pieces
        tray = getattr(arm, 'tray', None)       # Arm loads the spots from calibration.yaml
        self.spots = max(TOKENS.values()) if tray is None else len(tray)
        if not self.spots and spares is None:
            raise ValueError('config/calibration.yaml has no tray spots')
        self.score = {'player': 0, 'robot': 0, 'draw': 0}
        self.message = ''
        self._published = None
        self._reset()

    def _reset(self):
        self.board = EMPTY * 9      # only holds moves that are really on the board
        self.state = State.SETUP
        self.first_shape = None     # the shape that moves first this game, once chosen
        self.spot = 0               # next unused tray spot (0-based)
        self.target = None          # square the robot is playing
        self._from_tray = True      # the token being moved came from the tray (not the camera's spares)
        self._robot_tray = {}       # {board square: tray spot} for tray-mode cleanup
        self.result = None          # 'player', 'robot' or 'draw' once the game is over
        self._unseen = False        # PLACE_HELP was asked because the camera saw no token
        self._overruled = set()     # camera disagreements the player has dismissed this game
        # what seen_move() is watching during the player's turn
        self._turn_mark = None      # camera readings up to this one are from before the turn
        self._change, self._changed_at = set(), 0.0
        self._shape = None          # the last shape read on a newly occupied square
        self._hinted = False        # the message is about something wrong on the board

    def snapshot(self):
        """The game as published on /game_state (see README)."""
        aiming = self.state in (State.ROBOT_TURN, State.PICK_HELP, State.PLACE_HELP)
        return {'board': self.board, 'player': self.player, 'robot': self.robot,
                'state': self.state.name, 'robot_target': self.target if aiming else None,
                'message': self.message, 'result': self.result, 'score': dict(self.score),
                'first': self._first_mover()}

    def _first_mover(self):
        if self.first_shape is None:
            return None
        return 'player' if self.first_shape == self.player else 'robot'

    # Input

    def start(self):
        """Park the arm, then ask who moves first or start with the configured side."""
        if self.state != State.SETUP:
            return
        self.arm.park()
        if self.first == 'ask':
            self._tell(f'New game: you are {self.player}, the robot is {self.robot}. Who goes first?',
                       State.CHOOSE_FIRST, command=FIRST_COMMAND)
        else:
            self._begin(self.first)

    def choose_first(self, who):
        """Start the game with 'player' or 'robot' moving first. Return False if it is not asked for."""
        if self.state != State.CHOOSE_FIRST:
            self.log.warning(f'Ignored /first_player: {self._why_not_now()}')
            return False
        who = str(who).strip().lower()
        if who not in ('player', 'robot'):
            self._tell(f"Rejected: {who!r} is not 'player' or 'robot'. Who goes first?", warn=True)
            return False
        self._begin(who)
        return True

    def _begin(self, who):
        robot_first = who == 'robot'
        self.first_shape = self.robot if robot_first else self.player
        self._tell(f'New game: you are {self.player}, the robot is {self.robot}. '
                   f'{"The robot goes" if robot_first else "You go"} first.')
        self.log.info(show(self.board))
        if self.spots < TOKENS[robot_first] and not self._spares_on():
            self.log.warning(f'The tray has {self.spots} spots in calibration.yaml, but the robot can need '
                             f'{TOKENS[robot_first]} tokens in a game. It will ask for a refill when they run out.')
        if robot_first:
            self._robot_turn()
        elif self._board_matches():     # the board has to start empty, as it does for the robot
            self._wait_for_player()

    def player_move(self, square):
        """Record the player's move and play the robot's reply. Return False if it is rejected."""
        if self.state != State.PLAYER_TURN:
            self.log.warning(f'Ignored square {square}: {self._why_not_now()}')
            return False
        if square not in legal_moves(self.board):
            problem = 'is already taken' if 1 <= square <= 9 else 'does not exist'
            self._tell(f'Rejected: square {square} {problem}. Enter a free square from 1 to 9.', warn=True)
            return False
        self.state = State.ROBOT_TURN
        self._record(square, self.player)
        if not self._check_over():
            self._robot_turn()
        return True

    def resume(self):
        """Carry on after the player has helped. Return False if no help was asked for."""
        if self.state not in HELP_STATES:
            self.log.warning('Ignored /resume: the robot is not waiting for help.')
            return False
        asked, self.state = self.state, State.ROBOT_TURN
        if asked == State.PICK_HELP:
            if self.spot >= self.spots:
                self.spot = 0       # the tray has been refilled
            self._tell('Trying again. Keep clear of the arm.')
            self._move_token()
        elif asked == State.PLACE_HELP:
            if self._unseen:
                self._tell('Checking the board again.')
                self._look_for_token_again()
            self._finish_robot_move()
        else:
            self._tell('Checking the board again.')
            self._accept_board()
            first = self.first_shape or 'X'
            to_move = first if self.board.count('X') == self.board.count('O') else other(first)
            if to_move == self.robot:
                self._play_robot_move()
            else:
                self._wait_for_player()
        return True

    def new_game(self):
        """Start the next game once this one is over. Return False if it is still on."""
        if self.state != State.GAME_OVER:
            self.log.warning('Ignored /new_game: this game is not over yet.')
            return False
        self._reset()
        self.start()
        return True

    # Turns

    def _wait_for_player(self):
        self._turn_mark = self.camera.mark() if self.camera else None
        self._change, self._hinted = set(), False
        self._tell(self._your_turn(), State.PLAYER_TURN)

    def _your_turn(self):
        if self.camera_moves and self._camera_on():
            how = 'place your token on the board (or enter its square)'
        else:
            how = 'place your token, then enter its square'
        return f'Your turn ({self.player}): {how}.'

    def _robot_turn(self):
        self.state = State.ROBOT_TURN
        self.target = None
        if self._board_matches():
            self._play_robot_move()

    def _play_robot_move(self):
        self.target = best_move(self.board, self.robot)
        self._tell(f'The robot ({self.robot}) is playing square {self.target}. Keep clear of the arm.')
        self._move_token()

    def _move_token(self):
        """Carry a token to the target square: one the camera sees beside the board, or the next on
        the tray."""
        self._unseen = False
        before = self.camera.mark() if self.camera else None
        if self._spares_on():
            piece = self._choose_spare()
            if piece is None:
                self._ask_for_help(
                    State.PICK_HELP,
                    f'the camera sees no {self.robot} piece the robot can reach. Stand one beside the board, '
                    'marker up, where the camera can see it.')
                return
            self._from_tray = False
            picked = self.arm.pick_at(self.robot, piece['x'], piece['y'], piece['z'], piece['angle'])
            if not picked:
                self._ask_for_help(
                    State.PICK_HELP,
                    f'the robot could not pick up the {self.robot} piece with marker {piece["id"]} at '
                    f'({piece["x"]:.2f}, {piece["y"]:.2f}). Stand it upright, marker up, and the robot will try '
                    'again.')
                return
        else:
            if self.spot >= self.spots:
                self._ask_for_help(
                    State.PICK_HELP,
                    f'the robot has no {self.robot} tokens left. Refill tray spots 1 to {self.spots}.')
                return
            self._from_tray = True
            if not self.arm.pick(self.robot, self.spot):
                self._ask_for_help(
                    State.PICK_HELP,
                    f'the robot could not pick up the {self.robot} token from tray spot {self.spot + 1}. '
                    'Seat the token properly on that spot and the robot will try again.')
                return
        if not self.arm.place(self.robot, self.target):
            self._ask_for_help(
                State.PLACE_HELP,
                f'the robot could not place its {self.robot} token on square {self.target}. Put that token '
                f'on square {self.target} by hand (take it from the gripper if it is still there).')
        elif self._camera_on():
            self.arm.park()     # out of the camera's view
            # Until the camera has looked again, its newest reading may show the arm over the square.
            self.camera.wait_for(lambda board: True, min(SETTLE, self.camera_wait), after=self.camera.mark())
            if self._camera_sees_token(after=before):
                self._finish_robot_move(parked=True)
            else:
                self._unseen = True
                self._ask_for_help(
                    State.PLACE_HELP,
                    f'the camera cannot see the {self.robot} token on square {self.target}. '
                    'Make sure it is on that square.', park=False)
        else:
            self._finish_robot_move()

    def _finish_robot_move(self, parked=False):
        """The robot's token is on the target square: record it, get out of the way, check the game."""
        self._record(self.target, self.robot)
        if self._from_tray:
            self._robot_tray[self.target] = self.spot
            self.spot += 1
        if not parked:
            self.arm.park()
        if not self._check_over():
            self._wait_for_player()

    def _ask_for_help(self, state, problem, park=True):
        if park:
            self.arm.park()     # the player only reaches in while the arm is parked
        self._tell(f'HELP NEEDED: {problem} Then send /resume.', state, command=RESUME_COMMAND, warn=True)

    def _record(self, square, shape):
        self.board = self.board[:square - 1] + shape + self.board[square:]
        self._tell(f'{shape} on square {square}.')
        self.log.info(show(self.board))

    def _return_pieces(self):
        """Return pieces from the board back to their original positions outside the board."""
        if self.board_pieces is not None and self.board_pieces.present() and (
                hasattr(self.arm, 'pick_at') and hasattr(self.arm, 'place_at')):
            # Wait briefly so the camera sees the board cleanly after the final park/move.
            time.sleep(0.4)
            on_board = sorted(self.board_pieces.fresh() or [],
                              key=lambda p: (0 if p['shape'] == 'O' else 1, p['id']))
            if on_board:
                self._tell('Returning pieces to their original spots outside the board. Keep clear of the arm.')
            failed = []
            for piece in on_board:
                home = self.spares.home_of(piece['id']) if self.spares is not None else None
                if home is None:
                    self.log.warning(f"No saved home spot for {piece['shape']} (marker {piece['id']}); skipping.")
                    failed.append(piece['id'])
                    continue
                self.log.info(f"Returning {piece['shape']} (marker {piece['id']}) from "
                              f"({piece['x']:.3f}, {piece['y']:.3f}) to ({home['x']:.3f}, {home['y']:.3f}).")
                pick_fn = getattr(self.arm, 'pick_from_board', self.arm.pick_at)
                picked = pick_fn(piece['shape'], piece['x'], piece['y'], piece['z'], piece['angle'])
                if not picked:
                    failed.append(piece['id'])
                    continue
                if hasattr(self.arm, 'place_off_board'):
                    placed = self.arm.place_off_board(piece['shape'], home['x'], home['y'], home['z'])
                else:
                    placed = self.arm.place_at(piece['shape'], home['x'], home['y'], home['z'], home['angle'])
                if not placed:
                    failed.append(piece['id'])
                    self.log.warning(f"Could not place {piece['shape']} (marker {piece['id']}) back at "
                                     f"({home['x']:.3f}, {home['y']:.3f}); stopping cleanup so held piece is safe.")
                    break
            if failed:
                self.log.warning(f'Could not return marker(s) {failed} to their home spots.')
            if on_board:
                self.arm.park()
            return
        if self._robot_tray and hasattr(self.arm, 'return_to_tray'):
            failed = []
            for square, spot in sorted(self._robot_tray.items()):
                if not self.arm.return_to_tray(self.robot, square, spot):
                    failed.append(square)
            if failed:
                self.log.warning(f'Could not return robot tokens from squares {failed} to the tray.')
            self.arm.park()

    def _check_over(self):
        """End the game, score it and announce the result if there is a win or a draw."""
        win = winner(self.board)
        if win is None and not is_draw(self.board):
            return False
        self.result = 'draw' if win is None else 'player' if win == self.player else 'robot'
        self.score[self.result] += 1
        self._return_pieces()
        outcome = {'draw': 'a draw', 'player': 'you win', 'robot': 'the robot wins'}[self.result]
        self._tell(f'Game over: {outcome}. Check the pieces outside the board, '
                   'then send /new_game.', State.GAME_OVER, command=NEW_GAME_COMMAND)
        self.log.info(f'Score: you {self.score["player"]}, robot {self.score["robot"]}, '
                      f'draws {self.score["draw"]}.')
        return True

    # The camera

    def _spares_on(self):
        return self.spares is not None and self.spares.present()

    def _choose_spare(self):
        """The robot's piece to pick: of those the camera sees off the board that the wrist can grip,
        the one nearest the target square. None if there is none."""
        pieces = self.spares.fresh() or []
        can_pick = getattr(self.arm, 'can_pick_at', lambda *args: True)
        usable = [p for p in pieces if p['shape'] == self.robot and can_pick(self.robot, p['x'], p['y'], p['angle'])]
        if not usable:
            return None
        square = getattr(self.arm, 'squares', {}).get(self.target)
        if square is None:
            return usable[0]
        return min(usable, key=lambda p: (p['x'] - square[0]) ** 2 + (p['y'] - square[1]) ** 2)

    def _camera_on(self):
        return self.camera is not None and self.camera.present()

    def _differences(self, seen):
        """{(square, 'extra' or 'missing')} where the camera sees a square occupied that the record
        has empty, or the other way round, leaving out those the player has already dismissed.

        Only occupancy counts: a piece read as the other shape, or not read at all (COVERED),
        cannot send the arm onto a token.
        """
        return {(square, 'extra' if known == EMPTY else 'missing')
                for square, (known, shape) in enumerate(zip(self.board, seen), start=1)
                if (known == EMPTY) != (shape == EMPTY)} - self._overruled

    def seen_move(self):
        """The square the camera shows the player has just played, else None. Call it often.

        A move is exactly one newly occupied square, with every other square as recorded, that
        stays so for `steady` seconds, or twice that if the player's shape is never read there.
        Only readings from this turn count. A change that stays but is not a move is explained
        to the player instead.
        """
        if self.state != State.PLAYER_TURN or not self.camera_moves or not self._camera_on():
            return None
        seen = self.camera.wait_for(lambda board: True, 0, after=self._turn_mark)
        if seen is None:
            return None
        wrong, now = self._differences(seen), self.clock()
        # Only occupancy restarts the clock: a weak marker flickers between its shape and '?'.
        if wrong != self._change:
            self._change, self._changed_at, self._shape = wrong, now, None
        if not wrong:
            if self._hinted:
                self._hinted = False
                self._tell(self._your_turn())
            return None
        new = sorted(square for square, kind in wrong if kind == 'extra')
        one_new = len(wrong) == 1 and len(new) == 1
        if one_new and seen[new[0] - 1] not in (COVERED, self._shape):
            if self._shape:             # a different token has been put there
                self._changed_at = now
            self._shape = seen[new[0] - 1]
        held = now - self._changed_at
        if one_new and self._shape != self.robot:
            if held < (self.steady if self._shape == self.player else 2 * self.steady):
                return None
            self.log.info(f'The camera shows your move on square {new[0]}.')
            return new[0]
        if held >= 2 * self.steady:
            if one_new:
                problem = (f'it reads an {self.robot} on square {new[0]}, but you play {self.player}. '
                           'If that is your token, enter its square.')
            elif len(new) == len(wrong):
                squares = ', '.join(str(square) for square in new)
                problem = f'it sees new pieces on squares {squares}. Leave only the one you are playing.'
            else:
                problem = f'it sees a different board. Please {self._fixes(wrong)}.'
            self._hint(f'Check the board: {problem}')
        return None

    def _hint(self, message):
        if message != self.message:
            self._hinted = True
            self._tell(message, warn=True)

    def _fixes(self, wrong):
        """What the player has to do to make the real board match the record."""
        fixes = [f'put the {self.board[square - 1]} back on square {square}'
                 for square, kind in sorted(wrong) if kind == 'missing']
        extra = [str(square) for square, kind in sorted(wrong) if kind == 'extra']
        if extra:
            squares = 'square' if len(extra) == 1 else 'squares'
            fixes.append(f'clear {squares} {", ".join(extra)}')
        return ' and '.join(fixes)

    def _look(self):
        """The camera's board, as soon as it agrees with the record or after camera_wait seconds.
        None if there is no camera or it has reported nothing."""
        if not self._camera_on():
            return None
        return self.camera.wait_for(lambda seen: not self._differences(seen), self.camera_wait)

    def _board_matches(self):
        """Check the camera against the record, before a game and before the robot plans.
        False if help was asked for."""
        if not self._camera_on():
            return True
        seen = self._look()
        if seen is None:
            self.log.warning('The camera has not reported the board yet: carrying on without the check.')
            return True
        wrong = self._differences(seen)
        if wrong:
            # the arm has been parked since the last move
            self._ask_for_help(State.BOARD_HELP,
                               f'the camera sees a different board. Please {self._fixes(wrong)}.', park=False)
            return False
        for square, (known, shape) in enumerate(zip(self.board, seen), start=1):
            if {known, shape} == {'X', 'O'}:
                self.log.warning(f'The camera reads square {square} as {shape}, but the game has {known} there. '
                                 'Carrying on.')
        return True

    def _accept_board(self):
        """After BOARD_HELP: whatever the camera still disagrees about, the player's word stands."""
        seen = self._look()
        if seen is None:
            return
        wrong = self._differences(seen)
        if wrong:
            self._overruled |= wrong
            squares = ', '.join(str(square) for square, _ in sorted(wrong))
            self.log.warning(f'The camera still disagrees about square {squares}. Carrying on, and ignoring '
                             'that for the rest of this game. A move the camera cannot see has to be entered.')

    def _camera_sees_token(self, after=None):
        """True once the camera shows the target square occupied (by either shape or COVERED,
        as a misread shape does not mean the token is missing)."""
        seen = self.camera.wait_for(lambda board: board[self.target - 1] != EMPTY, self.camera_wait, after)
        if seen is None or seen[self.target - 1] == EMPTY:
            return False
        if seen[self.target - 1] not in (self.robot, COVERED):
            self.log.warning(f'The camera reads the token on square {self.target} as {seen[self.target - 1]}.')
        return True

    def _look_for_token_again(self):
        """After a PLACE_HELP the camera asked for: if it still sees nothing, believe the player."""
        if self._camera_on() and not self._camera_sees_token():
            self._overruled.add((self.target, 'missing'))
            self.log.warning(f'The camera still cannot see a token on square {self.target}. Carrying on, and '
                             'ignoring that for the rest of this game.')

    # Output

    def _tell(self, message, state=None, command=None, warn=False):
        """Log a line for the player, move to `state` if given, and publish both together."""
        if state is not None:
            self.state = state
        self.message = message
        text = message if command is None else f'{message}\nRun: {command}'
        # ROS loggers reject a call site that changes severity, hence the two calls
        if warn:
            self.log.warning(text)
        else:
            self.log.info(text)
        snapshot = self.snapshot()
        if snapshot != self._published:
            self._published = snapshot
            self.publish(snapshot)

    def _why_not_now(self):
        if self.state == State.CHOOSE_FIRST:
            return f'choose who goes first. Run: {FIRST_COMMAND}'
        if self.state == State.GAME_OVER:
            return f'the game is over. To play again run: {NEW_GAME_COMMAND}'
        if self.state in HELP_STATES:
            return f'the robot is waiting for help. See HELP NEEDED above, then run: {RESUME_COMMAND}'
        return 'it is not your turn yet.'


def create_node(arm):
    """Return (node, game, play) for a GameManager driving `arm`.

    The node receives the topics, so spin it on another thread. play() runs the games on the
    calling thread until ROS shuts down. That keeps the arm calls on the main thread, where
    Ctrl-C interrupts them and an arm error ends the program.
    """
    import rclpy
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Empty, Int8, String

    node = rclpy.create_node('game_manager')
    # Transient local: a game view started later can still ask for the current state.
    states = node.create_publisher(
        String, 'game_state', QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    camera = CameraBoard(lambda: node.count_publishers('board_state') > 0)
    spare_age = node.declare_parameter('spare_age', SPARE_AGE).value
    spares = SparePieces(lambda: node.count_publishers('spare_pieces') > 0, spare_age)
    board_pieces = SparePieces(lambda: node.count_publishers('board_pieces') > 0, spare_age)
    game = GameManager(arm, node.declare_parameter('player', 'X').value, node.get_logger(),
                       publish=lambda snapshot: states.publish(String(data=json.dumps(snapshot))),
                       camera=camera,
                       camera_wait=node.declare_parameter('camera_wait', CAMERA_WAIT).value,
                       camera_moves=node.declare_parameter('camera_moves', True).value,
                       steady=node.declare_parameter('camera_steady', STEADY).value,
                       spares=spares,
                       board_pieces=board_pieces,
                       first=node.declare_parameter('first', 'ask').value)
    inbox = queue.Queue()
    waiting = threading.Event()     # set while the game is ready for the next input

    def offer(step, what):
        # Input that arrives while the arm is moving is dropped, not queued, so a move
        # typed during the robot's turn is never played later.
        if waiting.is_set():
            waiting.clear()
            inbox.put(step)
        else:
            node.get_logger().warning(f'Ignored {what}: the robot is busy. Send it again when asked.')

    def on_player_move(msg):
        offer(lambda: game.player_move(msg.data), f'square {msg.data}')

    def on_resume(msg):
        offer(game.resume, '/resume')

    def on_new_game(msg):
        offer(game.new_game, '/new_game')

    def on_first_player(msg):
        offer(lambda: game.choose_first(msg.data), f'/first_player {msg.data!r}')

    def on_board_state(msg):
        # Taken even while the robot is busy: the game thread may be waiting for it.
        if not camera.update(msg.data):
            node.get_logger().warning(f'Ignored /board_state {msg.data!r}: expected 9 of X, O, ? or space.')

    def on_spare_pieces(msg):
        try:
            pieces = json.loads(msg.data)
        except ValueError:
            pieces = None
        if not spares.update(pieces):
            node.get_logger().warning('Ignored /spare_pieces: expected a JSON list of pieces.',
                                      throttle_duration_sec=5.0)

    def on_board_pieces(msg):
        try:
            pieces = json.loads(msg.data)
        except ValueError:
            pieces = None
        if not board_pieces.update(pieces):
            node.get_logger().warning('Ignored /board_pieces: expected a JSON list of pieces.',
                                      throttle_duration_sec=5.0)

    def play():
        game.start()
        waiting.set()
        while rclpy.ok():
            try:
                step = inbox.get(timeout=0.2)
            except queue.Empty:
                square = game.seen_move() if waiting.is_set() else None
                if square is None:
                    continue
                waiting.clear()     # busy from here on, as for a typed move

                def step():
                    game.player_move(square)
            step()
            waiting.set()

    node.create_subscription(Int8, 'player_move', on_player_move, 10)
    node.create_subscription(Empty, 'resume', on_resume, 10)
    node.create_subscription(Empty, 'new_game', on_new_game, 10)
    node.create_subscription(String, 'first_player', on_first_player, 10)
    node.create_subscription(String, 'board_state', on_board_state, 10)
    node.create_subscription(String, 'spare_pieces', on_spare_pieces, 10)
    node.create_subscription(String, 'board_pieces', on_board_pieces, 10)
    return node, game, play


def _spin(executor):
    from rclpy.executors import ExternalShutdownException

    try:
        executor.spin()
    except ExternalShutdownException:
        pass


def main(args=None):
    import rclpy
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions

    from unbeatabot.arm import Arm

    # Without ROS's signal handler, Ctrl-C raises KeyboardInterrupt inside whatever the arm
    # is waiting on, so no further move is sent.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    spinner = None
    try:
        node, _, play = create_node(Arm())
        executor = SingleThreadedExecutor()
        executor.add_node(node)
        spinner = threading.Thread(target=_spin, args=(executor,), daemon=True)
        spinner.start()
        play()
    except KeyboardInterrupt:
        pass
    finally:
        # ros2 launch sends a second SIGINT, which must not cut the cleanup short
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        rclpy.try_shutdown()
        if spinner:
            spinner.join(timeout=1.0)
