"""Report the board from its ArUco markers on /board_state, for the game manager.

    ros2 run unbeatabot marker_input --ros-args -p camera:=0

A square whose own marker is hidden is occupied. Each reading is 9 characters, one per
square: ' ' empty, 'X' or 'O' when the marker on top of the token there is read, and '?'
when it is not. A reading is sent (std_msgs/msg/String, several times a second) only while
the occupied squares have stayed the same for `still` seconds. The game manager takes the
player's moves from these readings, so nothing is sent on /player_move.

Occupancy needs only the square markers, so it does not depend on where the corner markers
are glued. At least two of the four corner markers, which pieces never cover, have to be in
view: otherwise the camera may not be seeing the board at all, and nothing is sent.

`camera` is a device number or a stream URL and `focus` a fixed focus, as for camera_input.
"""
import math

import cv2
import numpy as np

from unbeatabot.markers import COVERED, EMPTY, square_centre

MIN_CORNERS = 2     # corner markers that must be in view
NEAR = 0.6          # a token's marker belongs to a square within this fraction of the marker spacing
OFF = 0.25          # a square marker this far (in squares) from its place in the grid is misplaced


def misplaced(centres):
    """The squares whose marker is not where it belongs among the others.

    `centres` is {square: pixel centre} of the square markers in view. Needs six of them: with
    fewer, nothing is reported.
    """
    if len(centres) < 6:
        return set()
    squares = sorted(centres)
    pixels = np.array([centres[s] for s in squares], np.float64)
    grid = np.array([square_centre(s, 1.0) for s in squares], np.float64)
    h, _ = cv2.findHomography(pixels, grid, cv2.RANSAC, OFF)
    if h is None:
        return set()
    mapped = cv2.perspectiveTransform(pixels.reshape(-1, 1, 2), h).reshape(-1, 2)
    return {s for s, found, belongs in zip(squares, mapped, grid) if math.dist(found, belongs) > OFF}


class BoardReader:
    """Turns the markers seen in each picture (markers.detect) into readings of the board."""

    def __init__(self, layout, still=0.5):
        self.layout, self.still = layout, still
        self.wrong = set()          # squares whose marker is glued or lying somewhere else
        self.changing = set()       # squares that changed since the last reading was given
        self._where = {}            # {square: pixel centre of its marker when last seen}
        self._occupied, self._since = None, 0.0
        self._shapes = [COVERED] * 9

    def look(self, seen):
        """The board in this one picture, or None if the board is not in view."""
        if sum(i in seen for i in self.layout.corner_ids) < MIN_CORNERS:
            return None
        centres = {square: seen[i].centre for square, i in enumerate(self.layout.square_ids, start=1) if i in seen}
        if len(centres) >= 6:
            off = misplaced(centres)
            self.wrong = (self.wrong - set(centres)) | off
        for square in self.wrong:
            centres.pop(square, None)       # not evidence that the square is empty
        self._where.update(centres)
        cells = [EMPTY if square in centres else COVERED for square in range(1, 10)]
        for marker in seen.values():
            shape = self.layout.shape_of(marker.id)
            square = self._square_under(marker.centre, cells) if shape else None
            if square:
                cells[square - 1] = shape
        return ''.join(cells)

    def _square_under(self, point, cells):
        """The covered square a token's marker at this pixel sits on, or None."""
        if len(self._where) < 2:
            return None
        covered = [(math.dist(centre, point), square) for square, centre in self._where.items()
                   if cells[square - 1] != EMPTY]
        if not covered:
            return None
        distance, square = min(covered)
        spacing = min(math.dist(self._where[square], other) for s, other in self._where.items() if s != square)
        return square if distance < NEAR * spacing else None

    def update(self, seen, now):
        """The reading to send for this picture, or None while the board is out of view or the
        occupied squares have not yet held for `still` seconds."""
        board = self.look(seen)
        if board is None:
            self._occupied = None
            return None
        occupied = [cell != EMPTY for cell in board]
        if occupied != self._occupied:
            if self._occupied is not None:
                self.changing |= {i + 1 for i, (a, b) in enumerate(zip(occupied, self._occupied)) if a != b}
            self._occupied, self._since = occupied, now
            self._shapes = [COVERED] * 9
        # a weak token marker reads only now and then: keep its shape while the square stays occupied
        self._shapes = [cell if cell in ('X', 'O') else known for cell, known in zip(board, self._shapes)]
        if now - self._since < self.still:
            return None
        self.changing = set()
        return ''.join(shape if taken else EMPTY for taken, shape in zip(occupied, self._shapes))

    def problem(self, seen):
        """Why no reading can be given, for the log."""
        corners = sum(i in seen for i in self.layout.corner_ids)
        if corners < MIN_CORNERS:
            return (f'Cannot see the board: {corners} of its 4 corner markers are in view and {MIN_CORNERS} are '
                    f'needed. Marker IDs in view: {sorted(seen) or "none"}.')
        squares = ', '.join(str(s) for s in sorted(self.changing)) or 'some'
        return (f'The board will not hold still (squares {squares}): look for a hand, glare, or a marker that '
                'only reads now and then.')


def main(args=None):
    import time

    import rclpy
    from rclpy.executors import ExternalShutdownException
    from std_msgs.msg import String

    from unbeatabot.camera_input import open_camera
    from unbeatabot.markers import Layout, detect

    rclpy.init(args=args)
    node = rclpy.create_node('marker_input')
    log = node.get_logger()
    source = node.declare_parameter('camera', '0').value
    still = node.declare_parameter('still', 0.5).value
    focus = node.declare_parameter('focus', 15).value
    layout = Layout.load()
    camera = open_camera(source, focus)
    if not camera.isOpened():
        log.error(f'Cannot open camera {source!r}.')
        rclpy.shutdown()
        return
    publisher = node.create_publisher(String, 'board_state', 10)
    reader = BoardReader(layout, still)
    state = {'board': None, 'read': time.monotonic()}

    def tick():
        ok, frame = camera.read()
        if not ok:
            log.warning('No frame from the camera.', throttle_duration_sec=3.0)
            return
        seen = detect(frame, layout.dictionary)
        now = time.monotonic()
        board = reader.update(seen, now)
        for square in sorted(reader.wrong):
            log.error(f'The marker for square {square} (ID {layout.square_ids[square - 1]}) is not in square '
                      f'{square}: move it there. The square reads as occupied until then.',
                      throttle_duration_sec=5.0)
        if board is None:
            if now - state['read'] > 3.0:
                log.warning(reader.problem(seen), throttle_duration_sec=3.0)
            return
        state['read'] = now
        publisher.publish(String(data=board))
        if board != state['board']:
            state['board'] = board
            rows = ' / '.join(' '.join(c if c != EMPTY else '.' for c in board[r:r + 3]) for r in (0, 3, 6))
            log.info(f'Board: {rows}')

    node.create_timer(0.1, tick)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        camera.release()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
