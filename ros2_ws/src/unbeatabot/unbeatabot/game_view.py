"""The game screen: shows the game and lets the player play by clicking.

    ros2 run unbeatabot game_view
    ros2 launch unbeatabot unbeatabot.launch.py view:=true

It draws /game_state (the game manager's JSON, see README) in a window: the board with the
number in each empty square, the square the robot is playing, whose turn it is, the last
message, the result and the score. Help states are shown in red with what to do.

    You first / Robot first before each game: who moves first (/first_player); keys 1 and 2
    click an empty square   during your turn: plays it (/player_move, as keyboard_input does)
    N                       after a game: start the next one (/new_game)
    R                       when the robot asks for help: carry on once it is done (/resume)
    Q or Esc                close the window

If something publishes /board_state (the camera), its board is drawn small beside the game's,
with any square where the two disagree in red. `size` is the board's side in pixels (default 600).

render() and square_at() are plain Python (numpy and OpenCV), so they can be tested without ROS.
"""
import json

import cv2
import numpy as np

MARGIN = 0.06           # of the board side, around the grid
PANEL = 0.36            # of the board side: the text under the board
SIDE = 0.4              # of the board side: the camera's board beside the game's
INK = (40, 40, 40)
PAPER = (245, 245, 240)
SHAPES = {'X': (190, 90, 20), 'O': (30, 80, 210)}      # BGR
TARGET = (120, 220, 255)
HELP = (30, 30, 210)
WRONG = (190, 190, 250)     # a square where the camera and the game disagree
GOOD = (40, 140, 40)
FONT = cv2.FONT_HERSHEY_SIMPLEX
HELP_STATES = ('PICK_HELP', 'PLACE_HELP', 'BOARD_HELP')
BUTTON = (225, 235, 225)
FIRST_KEYS = {ord('1'): 'player', ord('2'): 'robot'}
RESULTS = {'player': 'You win!', 'robot': 'The robot wins.', 'draw': "It's a draw."}


def _grid(size):
    """(left, top, cell) of the 3x3 grid in a board of `size` pixels."""
    margin = int(size * MARGIN)
    return margin, margin, (size - 2 * margin) // 3


def square_at(x, y, size):
    """The square (1-9) under pixel (x, y) of a board drawn `size` pixels wide, or None off the grid."""
    left, top, cell = _grid(size)
    col, row = (x - left) // cell, (y - top) // cell
    if x < left or y < top or not (0 <= col < 3 and 0 <= row < 3):
        return None
    return int(row * 3 + col + 1)


def _cell_box(square, left, top, cell):
    row, col = divmod(square - 1, 3)
    return left + col * cell, top + row * cell


def _draw_shape(img, shape, x0, y0, cell, thickness):
    pad = cell // 5
    colour = SHAPES[shape]
    if shape == 'X':
        cv2.line(img, (x0 + pad, y0 + pad), (x0 + cell - pad, y0 + cell - pad), colour, thickness, cv2.LINE_AA)
        cv2.line(img, (x0 + cell - pad, y0 + pad), (x0 + pad, y0 + cell - pad), colour, thickness, cv2.LINE_AA)
    else:
        cv2.circle(img, (x0 + cell // 2, y0 + cell // 2), cell // 2 - pad, colour, thickness, cv2.LINE_AA)


def _draw_board(img, board, left, top, cell, numbers=True, target=None, wrong=()):
    for square in range(1, 10):
        x0, y0 = _cell_box(square, left, top, cell)
        if square == target:
            cv2.rectangle(img, (x0, y0), (x0 + cell, y0 + cell), TARGET, -1)
        if square in wrong:
            cv2.rectangle(img, (x0, y0), (x0 + cell, y0 + cell), WRONG, -1)
        shape = board[square - 1] if board else ' '
        if shape in SHAPES:
            _draw_shape(img, shape, x0, y0, cell, max(2, cell // 12))
        elif shape == '?':
            _centred(img, '?', x0 + cell // 2, y0 + cell // 2, cell / 70, INK, max(1, cell // 40))
        elif numbers:
            _centred(img, str(square), x0 + cell // 2, y0 + cell // 2, cell / 110, (170, 170, 170), max(1, cell // 60))
    for k in range(4):
        cv2.line(img, (left + k * cell, top), (left + k * cell, top + 3 * cell), INK, max(2, cell // 40))
        cv2.line(img, (left, top + k * cell), (left + 3 * cell, top + k * cell), INK, max(2, cell // 40))


def _centred(img, text, cx, cy, scale, colour, thickness):
    (w, h), _ = cv2.getTextSize(text, FONT, scale, thickness)
    cv2.putText(img, text, (int(cx - w / 2), int(cy + h / 2)), FONT, scale, colour, thickness, cv2.LINE_AA)


def _wrap(text, scale, width, thickness=1):
    """Split text into lines that fit `width` pixels."""
    lines, line = [], ''
    for word in text.split():
        trial = f'{line} {word}'.strip()
        if line and cv2.getTextSize(trial, FONT, scale, thickness)[0][0] > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def _occupied(cell):
    return cell not in (' ', '')


def disagreements(board, camera):
    """Squares where the camera's board and the game's disagree about whether they are occupied."""
    if not board or not camera or len(camera) != 9:
        return set()
    return {i + 1 for i, (a, b) in enumerate(zip(board, camera)) if _occupied(a) != _occupied(b)}


def headline(state):
    """(text, colour) of the big line under the board."""
    if not state:
        return 'Waiting for the game manager...', INK
    name, player = state.get('state'), state.get('player', 'X')
    if name == 'CHOOSE_FIRST':
        return 'Who goes first? Click a button (or press 1 or 2).', INK
    if name == 'GAME_OVER':
        return f'{RESULTS.get(state.get("result"), "Game over.")} Press N to play again.', GOOD
    if name in HELP_STATES:
        return 'HELP NEEDED: do as it says, then press R.', HELP
    if name == 'PLAYER_TURN':
        return f'Your turn ({player}): click a square.', INK
    if name == 'ROBOT_TURN':
        target = state.get('robot_target')
        where = f' on square {target}' if target else ''
        return f'The robot ({state.get("robot", "O")}) is playing{where}. Keep clear.', INK
    return 'Getting ready...', INK


def first_buttons(size):
    """{'player' | 'robot': (x0, y0, x1, y1)}: the two who-goes-first buttons over the board."""
    left, top, cell = _grid(size)
    gap = cell // 6
    width = (3 * cell - gap) // 2
    y0, y1 = top + cell, top + 2 * cell
    return {'player': (left, y0, left + width, y1),
            'robot': (left + width + gap, y0, left + 3 * cell, y1)}


def _draw_first_buttons(img, state, size):
    labels = {'player': f'You first ({state.get("player", "X")})',
              'robot': f'Robot first ({state.get("robot", "O")})'}
    thick = max(1, size // 300)
    for number, (who, (x0, y0, x1, y1)) in enumerate(first_buttons(size).items(), 1):
        cv2.rectangle(img, (x0, y0), (x1, y1), BUTTON, -1)
        cv2.rectangle(img, (x0, y0), (x1, y1), INK, thick + 1)
        cx = (x0 + x1) // 2
        _centred(img, labels[who], cx, (y0 + y1) // 2 - int(size * 0.02), size / 1100, INK, thick + 1)
        _centred(img, f'key {number}', cx, (y0 + y1) // 2 + int(size * 0.045), size / 1500, INK, thick)


def render(state, size=600, camera=None):
    """The screen for a /game_state dict (or None before the first one) as a BGR image.

    The board is `size` pixels wide with square 1 at the top left. With `camera` (a /board_state
    string) the camera's board is drawn small to the right, disagreements in red.
    """
    side = int(size * SIDE) if camera else 0
    img = np.full((size + int(size * PANEL), size + side, 3), PAPER, np.uint8)
    left, top, cell = _grid(size)
    board = (state or {}).get('board') or ' ' * 9
    name = (state or {}).get('state')
    target = state.get('robot_target') if state and name in ('ROBOT_TURN', 'PICK_HELP', 'PLACE_HELP') else None
    wrong = disagreements(board, camera)
    _draw_board(img, board, left, top, cell, numbers=name == 'PLAYER_TURN' or not state, target=target)
    if name == 'CHOOSE_FIRST':
        _draw_first_buttons(img, state, size)

    scale = size / 900
    thick = max(1, size // 300)
    y = top + 3 * cell + int(size * 0.07)
    text, colour = headline(state)
    if name in HELP_STATES:
        cv2.rectangle(img, (0, y - int(size * 0.05)), (size, y + int(size * 0.02)), (225, 225, 250), -1)
    for line in _wrap(text, scale * 1.15, size - 2 * left, thick + 1):
        cv2.putText(img, line, (left, y), FONT, scale * 1.15, colour, thick + 1, cv2.LINE_AA)
        y += int(size * 0.05)
    message = (state or {}).get('message', '')
    if name in HELP_STATES:
        message = message.replace('HELP NEEDED: ', '').replace(' Then send /resume.', '')
    for line in _wrap(message, scale * 0.85, size - 2 * left, thick)[:4]:
        cv2.putText(img, line, (left, y), FONT, scale * 0.85, HELP if name in HELP_STATES else INK, thick,
                    cv2.LINE_AA)
        y += int(size * 0.042)
    if state:
        score = state.get('score') or {}
        line = (f'You ({state.get("player", "X")}) {score.get("player", 0)}   '
                f'Robot ({state.get("robot", "O")}) {score.get("robot", 0)}   Draws {score.get("draw", 0)}')
        cv2.putText(img, line, (left, img.shape[0] - int(size * 0.03)), FONT, scale * 0.85, INK, thick, cv2.LINE_AA)

    if camera:
        c_cell = (side - left) // 3
        c_left, c_top = size, top + c_cell // 2
        cv2.putText(img, 'Camera sees', (c_left, c_top - int(size * 0.02)), FONT, scale * 0.8, INK, thick, cv2.LINE_AA)
        _draw_board(img, camera if len(camera) == 9 else ' ' * 9, c_left, c_top, c_cell, numbers=False, wrong=wrong)
        if wrong:
            squares = ', '.join(str(s) for s in sorted(wrong))
            cv2.putText(img, f'Differs: {squares}', (c_left, c_top + 3 * c_cell + int(size * 0.05)), FONT,
                        scale * 0.75, HELP, thick, cv2.LINE_AA)
    return img


def click_action(state, x, y, size=600):
    """('first_player', 'player' | 'robot') for a who-goes-first button, ('player_move', square)
    for a click on a free square during the player's turn, else None."""
    if state and state.get('state') == 'CHOOSE_FIRST':
        for who, (x0, y0, x1, y1) in first_buttons(size).items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return ('first_player', who)
        return None
    if not state or state.get('state') != 'PLAYER_TURN':
        return None
    square = square_at(x, y, size)
    board = state.get('board') or ' ' * 9
    if square is None or _occupied(board[square - 1]):
        return None
    return ('player_move', square)


def key_action(state, key):
    """'new_game' for N after a game, 'resume' for R during a help state, ('first_player', who) for
    1 or 2 while choosing who goes first, 'quit' for Q or Esc, else None."""
    name = (state or {}).get('state')
    if key in (ord('q'), ord('Q'), 27):
        return 'quit'
    if key in FIRST_KEYS and name == 'CHOOSE_FIRST':
        return ('first_player', FIRST_KEYS[key])
    if key in (ord('n'), ord('N')) and name == 'GAME_OVER':
        return 'new_game'
    if key in (ord('r'), ord('R')) and name in HELP_STATES:
        return 'resume'
    return None


def main(args=None):
    import rclpy
    from rclpy.qos import DurabilityPolicy, QoSProfile
    from std_msgs.msg import Empty, Int8, String

    rclpy.init(args=args)
    node = rclpy.create_node('game_view')
    size = int(node.declare_parameter('size', 600).value)
    view = {'game': None, 'camera': None}

    def on_game_state(msg):
        try:
            view['game'] = json.loads(msg.data)
        except ValueError:
            node.get_logger().warning('Ignored a /game_state that is not JSON.')

    def on_board_state(msg):
        if len(msg.data) == 9:
            view['camera'] = msg.data

    # Transient local, as the game manager publishes it: the current state arrives on start-up.
    node.create_subscription(String, 'game_state', on_game_state,
                             QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(String, 'board_state', on_board_state, 10)
    moves = node.create_publisher(Int8, 'player_move', 10)
    new_games = node.create_publisher(Empty, 'new_game', 10)
    resumes = node.create_publisher(Empty, 'resume', 10)
    firsts = node.create_publisher(String, 'first_player', 10)

    def choose_first(who):
        firsts.publish(String(data=who))
        node.get_logger().info(f'{"You go" if who == "player" else "The robot goes"} first.')

    window = 'Unbeatabot'
    cv2.namedWindow(window)

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            action = click_action(view['game'], x, y, size)
            if action and action[0] == 'first_player':
                choose_first(action[1])
            elif action:
                moves.publish(Int8(data=action[1]))
                node.get_logger().info(f'Played square {action[1]}.')

    cv2.setMouseCallback(window, on_mouse)
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.03)
            cv2.imshow(window, render(view['game'], size, view['camera']))
            action = key_action(view['game'], cv2.waitKey(20) & 0xFF)
            if action == 'quit' or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
            if isinstance(action, tuple) and action[0] == 'first_player':
                choose_first(action[1])
            elif action == 'new_game':
                new_games.publish(Empty())
            elif action == 'resume':
                resumes.publish(Empty())
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
