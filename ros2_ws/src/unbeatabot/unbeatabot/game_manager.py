"""Run one game: wait for the player's move, choose the robot's reply and move the arm.

    ros2 run unbeatabot game_manager --ros-args -p player:=O

`player` is the person's shape (X or O, default X). X always moves first. Moves arrive on
/player_move (std_msgs/msg/Int8, square 1-9). If the arm cannot finish its move, do what
the log asks and publish an empty message on /resume (std_msgs/msg/Empty).

GameManager is plain Python and takes the arm as an argument. ROS is only imported inside
the functions that need it, so the game can be tested without it.
"""
import logging
import queue
import signal
import threading
from enum import Enum, auto

from unbeatabot.game import EMPTY, best_move, is_draw, legal_moves, other, winner

RESUME_COMMAND = 'ros2 topic pub --once /resume std_msgs/msg/Empty'


class State(Enum):
    SETUP = auto()          # before start()
    PLAYER_TURN = auto()    # waiting for /player_move
    ROBOT_TURN = auto()     # the arm is working
    PICK_HELP = auto()      # waiting for /resume to try the pick again
    PLACE_HELP = auto()     # waiting for /resume after the player has placed the robot's token
    GAME_OVER = auto()


def show(board):
    """The board as three rows, with the square number on each empty square."""
    cells = [str(i + 1) if cell == EMPTY else cell for i, cell in enumerate(board)]
    return '\n---+---+---\n'.join(' ' + ' | '.join(cells[row:row + 3]) for row in (0, 3, 6))


class GameManager:
    """The turn loop of one game.

    Call start() once, then player_move() and resume() as they arrive. Each call returns
    when the game needs the next input, so it blocks while the arm is moving.
    """

    def __init__(self, arm, player='X', log=None):
        player = str(player).upper()
        if player not in ('X', 'O'):
            raise ValueError(f'player must be X or O, not {player!r}')
        self.arm = arm
        self.player, self.robot = player, other(player)
        self.log = log or logging.getLogger(__name__)
        self.board = EMPTY * 9      # only holds moves that are really on the board
        self.state = State.SETUP
        self.spot = 0               # next unused tray spot (0-based)
        self.target = None          # square of the robot's current or last move

    def start(self):
        """Park the arm and let X move first."""
        if self.state != State.SETUP:
            return
        self.log.info(f'New game: you are {self.player}, the robot is {self.robot}. '
                      f'Load the tray with {self.robot} tokens.\n{show(self.board)}')
        self.arm.park()
        if self.robot == 'X':
            self._robot_turn()
        else:
            self._wait_for_player()

    def player_move(self, square):
        """Record the player's move and play the robot's reply. Return False if it is rejected."""
        if self.state != State.PLAYER_TURN:
            self.log.warning(f'Ignored square {square}: {self._why_not_now()}')
            return False
        if square not in legal_moves(self.board):
            problem = 'is already taken' if 1 <= square <= 9 else 'does not exist'
            self.log.warning(f'Rejected: square {square} {problem}. Enter a free square from 1 to 9.')
            return False
        self._record(square, self.player)
        if not self._check_over():
            self._robot_turn()
        return True

    def resume(self):
        """Carry on after the player has helped. Return False if no help was asked for."""
        if self.state == State.PICK_HELP:
            self.state = State.ROBOT_TURN
            self._move_token()
        elif self.state == State.PLACE_HELP:
            self.state = State.ROBOT_TURN
            self._finish_robot_move()
        else:
            self.log.warning('Ignored /resume: the robot is not waiting for help.')
            return False
        return True

    def _wait_for_player(self):
        self.state = State.PLAYER_TURN
        self.log.info(f'Your turn ({self.player}): place your token, then enter its square.')

    def _robot_turn(self):
        self.state = State.ROBOT_TURN
        self.target = best_move(self.board, self.robot)
        self.log.info(f'The robot ({self.robot}) is playing square {self.target}. Keep clear of the arm.')
        self._move_token()

    def _move_token(self):
        """Carry the token on the next tray spot to the target square."""
        if not self.arm.pick(self.robot, self.spot):
            self._ask_for_help(
                State.PICK_HELP,
                f'could not pick up the {self.robot} token from tray spot {self.spot + 1}. '
                'Seat the token properly on that spot and the robot will try again.')
        elif not self.arm.place(self.robot, self.target):
            self._ask_for_help(
                State.PLACE_HELP,
                f'could not place its {self.robot} token on square {self.target}. Put that token on '
                f'square {self.target} by hand (take it from the gripper if it is still there).')
        else:
            self._finish_robot_move()

    def _ask_for_help(self, state, problem):
        self.arm.park()     # the player only reaches in while the arm is parked
        self.state = state
        self.log.warning(f'HELP NEEDED: the robot {problem}\nThen run: {RESUME_COMMAND}')

    def _finish_robot_move(self):
        """The robot's token is on the target square: record it, get out of the way, check the game."""
        self._record(self.target, self.robot)
        self.spot += 1
        self.arm.park()
        if not self._check_over():
            self._wait_for_player()

    def _record(self, square, shape):
        self.board = self.board[:square - 1] + shape + self.board[square:]
        self.log.info(f'{shape} on square {square}\n{show(self.board)}')

    def _check_over(self):
        """End the game and announce the result if there is a win or a draw."""
        win = winner(self.board)
        if win is None and not is_draw(self.board):
            return False
        self.state = State.GAME_OVER
        result = 'a draw' if win is None else 'you win' if win == self.player else 'the robot wins'
        self.log.info(f'Game over: {result}. Restart the game manager to play again.')
        return True

    def _why_not_now(self):
        if self.state == State.GAME_OVER:
            return 'the game is over. Restart the game manager to play again.'
        if self.state in (State.PICK_HELP, State.PLACE_HELP):
            return f'the robot is waiting for help. See HELP NEEDED above, then run: {RESUME_COMMAND}'
        return 'it is not your turn yet.'


def create_node(arm):
    """Return (node, game, play) for a GameManager driving `arm`.

    The node receives /player_move and /resume, so spin it on another thread. play() runs
    the game on the calling thread until ROS shuts down. That keeps the arm calls on the
    main thread, where Ctrl-C interrupts them and an arm error ends the program.
    """
    import rclpy
    from std_msgs.msg import Empty, Int8

    node = rclpy.create_node('game_manager')
    game = GameManager(arm, node.declare_parameter('player', 'X').value, node.get_logger())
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

    def play():
        game.start()
        waiting.set()
        while rclpy.ok():
            try:
                step = inbox.get(timeout=0.2)
            except queue.Empty:
                continue
            step()
            waiting.set()

    node.create_subscription(Int8, 'player_move', on_player_move, 10)
    node.create_subscription(Empty, 'resume', on_resume, 10)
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
