/** Real code from this project, shown on the landing page. Lightly trimmed (docstrings and error handling). */

// ros2_ws/src/unbeatabot/unbeatabot/game.py
export const GAME_LOGIC = `EMPTY = ' '
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),      # rows
         (0, 3, 6), (1, 4, 7), (2, 5, 8),      # columns
         (0, 4, 8), (2, 4, 6)]                 # diagonals


def winner(board):
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def legal_moves(board):
    return [i + 1 for i, cell in enumerate(board) if cell == EMPTY]


@lru_cache(maxsize=None)
def _score(board, to_move, me):
    """+1 win, 0 draw, -1 loss for \`me\`; faster wins score higher."""
    win = winner(board)
    if win:
        return (1 if win == me else -1) * (1 + board.count(EMPTY))
    if EMPTY not in board:
        return 0
    scores = [_score(board[:i] + to_move + board[i + 1:], other(to_move), me)
              for i, cell in enumerate(board) if cell == EMPTY]
    return max(scores) if to_move == me else min(scores)


def best_move(board, player):
    return max(legal_moves(board),
               key=lambda sq: _score(board[:sq - 1] + player + board[sq:],
                                     other(player), player))
`;

// ros2_ws/src/unbeatabot/unbeatabot/markers.py
export const CAMERA_READS = `def read_board(seen, layout, calibration=None):
    """The board as 9 characters (' ', 'X', 'O'), row by row."""
    where = locate_tokens(seen, layout, calibration=calibration)
    if where is None:
        return None
    cells = [EMPTY] * 9
    for marker_id, square in where.items():
        if not square:
            continue
        if cells[square - 1] != EMPTY:
            return None                       # two tokens on one square
        cells[square - 1] = layout.shape_of(marker_id)
    for square, marker_id in enumerate(layout.square_ids, start=1):
        if cells[square - 1] == EMPTY and marker_id not in seen:
            cells[square - 1] = COVERED       # hidden: a hand, the arm, or a piece
    return ''.join(cells)


class MarkerWatcher:
    def update(self, frame, now):
        state = read_board(detect(frame, self.layout.dictionary), self.layout)
        if state is None:
            return None
        if state != self._last:               # the picture changed: start the clock
            self._last, self._since = state, now
            return None
        if now - self._since < self.still:    # not still for long enough yet
            return None
        added = [i for i in range(9)
                 if self.settled[i] == EMPTY and state[i] != EMPTY]
        mine = [i for i in added if state[i] == self.player]
        if len(mine) != 1:
            return None
        self.settled = state
        return mine[0] + 1                    # the square the player just played
`;

// ros2_ws/src/unbeatabot/unbeatabot/game_manager.py
export const ROBOT_DECIDES = `def _robot_turn(self):
    self.state = State.ROBOT_TURN
    if self._board_matches():                 # the camera must agree with the game
        self._play_robot_move()


def _play_robot_move(self):
    self.target = best_move(self.board, self.robot)    # minimax, from game.py
    self._tell(f'The robot ({self.robot}) is playing square {self.target}.')
    self._move_token()


def _move_token(self):
    if not self.arm.pick(self.robot, self.spot):
        self._ask_for_help(State.PICK_HELP, 'could not pick up its piece')
    elif not self.arm.place(self.robot, self.target):
        self._ask_for_help(State.PLACE_HELP, 'could not place its piece')
    else:
        self._finish_robot_move()
`;

// ros2_ws/src/unbeatabot/unbeatabot/arm.py
export const ARM_MOVES = `def _down_and_up(self, shape, target, act):
    """Travel over target, go straight down, act(), and come back up."""
    x, y, z = target
    yaw = self._yaw(shape, x, y)              # the wrist turn the arm can reach
    travel_z = z + self.grasp['travel_height']
    if not self._move(x, y, travel_z, yaw):
        return False
    for height in (z + self.grasp['approach_height'],
                   z + self.grasp[shape]['grasp_height']):
        if not self._move(x, y, height, yaw):
            return False
    result = act()                            # close or open the gripper
    # lift even if act() failed, so the arm is never left low over the board
    up = (self._move(x, y, z + self.grasp['approach_height'], yaw)
          and self._move(x, y, travel_z, yaw))
    return bool(result) and up


def _move(self, x, y, z, yaw):
    self._call('set_tool', SetTool.Request(x=x, y=y, z=z,
                                           theta_x=180.0, theta_y=0.0, theta_z=yaw))
    # the driver says True even when the arm aborts, so read the pose back
    return math.dist(self._tool()[:3], (x, y, z)) <= REACHED
`;
