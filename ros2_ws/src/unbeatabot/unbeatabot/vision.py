"""Read the player's move from camera images. Plain OpenCV and numpy, no ROS.

The board is a white sheet taped to a darker table, split into a 3x3 grid by thin lines that run
to its edges. Square 1 is the top-left square in the camera picture and the squares run along the
rows (1 2 3 on top). Tokens are black foam: the O a solid disc, the X a cross.

The board and the camera do not move during a game, so the board is found once, on the empty
board at the start, and those corners are used for every frame after:

    corners = find_board(empty_frame)       # four outer corners in the image, or None
    square, shape = find_move(before, after, corners)
    board = read_board(warp(empty_frame, corners), warp(frame, corners))    # e.g. 'X   O    '

A board is a 9-character string like in game.py: 'X', 'O' or ' ' for squares 1 to 9.
"""
import cv2
import numpy as np

SIZE = 450
CELL = SIZE // 3
INSET = 0.15            # ignore this fraction of each cell's edge: the grid lines and the warp error
CHANGED = 0.04          # a new piece covers at least this fraction of its square's inner part
NOTCH = 0.10            # a notch deeper than this times the piece's size makes it an X
STILL = 6.0             # mean grey change between frames below which the picture is still
DIFF = 60               # a pixel that got this much darker (or lighter) counts as changed
BLANK = ' ' * 9         # an empty board, same as game.py's EMPTY nine times


def find_board(frame):
    """The board's four outer corners as float32 [[x, y]] in the order top-left, top-right,
    bottom-right, bottom-left, or None if no board-sized white sheet is in the frame.

    The board is the white sheet itself: the grid splits it into thirds, so its edge is the
    board's edge. Glare on a wooden table is bright too but still coloured, so the sheet is
    found by whiteness (brightness less twice the colour saturation). An opening removes strips
    of tape over the edges, and the arm, also white, is skipped because it is not a clean
    four-sided shape. Use it on the empty board: tokens near the edge cut into the outline.
    """
    hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV).astype(np.int16)
    white = np.clip(hsv[..., 2] - 2 * hsv[..., 1], 0, 255).astype(np.uint8)
    _, light = cv2.threshold(white, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    c = max(3, frame.shape[1] // 100) | 1       # wider than a pen line: grid lines to the edges split the sheet in 9
    light = cv2.morphologyEx(light, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (c, c)))
    k = max(3, frame.shape[1] // 40) | 1        # wider than a strip of tape, much smaller than the sheet
    light = cv2.morphologyEx(light, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    contours, _ = cv2.findContours(light, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = cv2.contourArea(contour)
        if area < 0.05 * white.size:
            return None
        if area > 0.8 * white.size:     # no table around it: not a sheet, just a plain picture
            continue
        hull = cv2.convexHull(contour)
        quad = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
        if len(quad) == 4 and area > 0.9 * cv2.contourArea(quad):
            pts = quad.reshape(4, 2).astype(np.float32)
            s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
            return np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]], np.float32)
    return None


def warp(frame, corners):
    """Top-down SIZE x SIZE grey view of the board, blurred a little."""
    target = np.array([[0, 0], [SIZE, 0], [SIZE, SIZE], [0, SIZE]], np.float32)
    flat = cv2.warpPerspective(frame, cv2.getPerspectiveTransform(corners, target), (SIZE, SIZE))
    return cv2.GaussianBlur(cv2.cvtColor(flat, cv2.COLOR_BGR2GRAY), (5, 5), 0)


def _inner(view, square):
    """The pixels of one square (1-9) of a top-down view, without its edge."""
    row, col = divmod(square - 1, 3)
    m = int(CELL * INSET)
    return view[row * CELL + m:(row + 1) * CELL - m, col * CELL + m:(col + 1) * CELL - m]


def _darker(before, after):
    """How much darker each pixel got between two top-down views (negative: lighter).

    The overall brightness change between the two pictures is removed first, so a light being
    switched on is not a move.
    """
    change = before.astype(np.int16) - after.astype(np.int16)
    return change - float(np.median(change))


def _scan(before, after):
    """(masks, hand): masks as in changes(); hand is True if a dark blob is bigger than a square."""
    darker = _darker(before, after)
    count, blobs = cv2.connectedComponents((darker > DIFF).astype(np.uint8))
    inner_area = _inner(blobs, 1).size
    cover = np.array([np.bincount(_inner(blobs, sq).ravel(), minlength=count) for sq in range(1, 10)])
    masks, hand = {}, False
    for blob in range(1, count):
        squares = np.flatnonzero(cover[:, blob] > CHANGED * inner_area) + 1
        if len(squares) == 0:
            continue
        mask = (blobs == blob).astype(np.uint8)
        if mask.sum() < CELL * CELL:
            squares = [int(cover[:, blob].argmax()) + 1]
        else:
            hand = True
        for sq in squares:
            masks[int(sq)] = masks.get(int(sq), 0) | mask
    return masks, hand


def changes(before, after):
    """{square: board-sized mask of what is new there} between two top-down views.

    Only pixels that got darker count: a token is black on white.
    Each dark blob goes to the square whose inner part it covers most, because a tall token
    leans into the next square in the picture. A blob bigger than a square is a hand or the
    arm, not a token, so it goes to every square it covers and the move is not read.
    """
    return _scan(before, after)[0]


def _lighter(before, after):
    """The squares where a lot of pixels got lighter: something was taken off them."""
    lighter = (_darker(before, after) < -DIFF).astype(np.uint8)
    return {sq for sq in range(1, 10) if _inner(lighter, sq).mean() > CHANGED}


def classify(mask):
    """'O' for a ring or a disc, 'X' for a cross or crossed strokes, from the mask of one new piece."""
    contours, hierarchy = cv2.findContours(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)),
                                           cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return None
    i = max(range(len(contours)), key=lambda k: cv2.contourArea(contours[k]) if hierarchy[0][k][3] < 0 else 0)
    if hierarchy[0][i][2] >= 0:                         # the outline has a hole in it: a ring
        return 'O'
    # An X has notches between its arms; a disc has none. The foam's side wall fills the notches
    # in part, so judge by the deepest notch (about 0.16 of the piece's size on the real X, under 0.05 on the disc).
    outline = contours[i]
    defects = cv2.convexityDefects(outline, cv2.convexHull(outline, returnPoints=False))
    deepest = 0.0 if defects is None else defects.reshape(-1, 4)[:, 3].max() / 256.0
    return 'X' if deepest > NOTCH * np.sqrt(cv2.contourArea(outline)) else 'O'


def find_move(before, after, corners):
    """(square, shape) of the one new piece between two camera frames, or None if nothing or
    more than one square changed."""
    masks = changes(warp(before, corners), warp(after, corners))
    if len(masks) != 1:
        return None
    (square, mask), = masks.items()
    return square, classify(mask)


def read_board(empty_view, view):
    """The whole board as 9 characters ('X', 'O' or ' ' per square 1 to 9, like game.py).

    Both arguments are top-down views from warp(): `empty_view` of the empty board, `view` of the
    board now. Whatever is darker than on the empty board is a piece, and classify() says which.
    Use it on a settled picture: a hand over the board reads as junk.
    """
    masks, _ = _scan(empty_view, view)
    board = [' '] * 9
    for square, mask in masks.items():
        board[square - 1] = classify(mask) or ' '
    return ''.join(board)


def diagnose(board, before, after, empty):
    """What happened between the last accepted picture and a new settled one: (move, problem).

    `board` is the 9 characters accepted last, `before` and `after` are top-down views (the
    accepted picture and the new one) and `empty` is the top-down view of the empty board.
    move is (square, shape) when exactly one new piece appeared and nothing else changed.
    problem is a short sentence when the change is not a legal move: two or more new pieces, a
    piece that disappeared or changed shape, or a new piece on a square that already had one.
    Both are None when nothing changed, or a hand or the arm is over the board.
    """
    masks, hand = _scan(before, after)
    if hand:
        return None, None
    lighter = _lighter(before, after)
    new, problems, now = [], [], None
    for square in sorted(set(masks) | lighter):
        was = board[square - 1]
        if was == ' ':
            shape = classify(masks[square]) if square in masks else None
            if shape:
                new.append((square, shape))
            continue
        if now is None:
            now = read_board(empty, after)      # only needed for squares that already had a piece
        if now[square - 1] == ' ':
            problems.append(f'the {was} on square {square} disappeared')
        elif now[square - 1] != was:
            problems.append(f'the {was} on square {square} changed shape to {now[square - 1]}')
        elif square in masks and square not in lighter:
            problems.append(f'a new piece sits on square {square}, where the {was} already was')
    if len(new) >= 2:
        problems.append(f'{len(new)} new pieces appeared (squares ' + ', '.join(str(s) for s, _ in new) + ')')
    if problems:
        return None, '; '.join(problems)
    return (new[0] if new else None), None


class MoveWatcher:
    """Turns a stream of frames into the player's moves and the board.

    Feed every frame to update(frame, now). The first frame with the board in it sets the
    board's corners and the empty board, so start it with the board empty and in view. The board
    then has to be still for `still` seconds before it is compared with the last settled picture,
    so a hand over the board is ignored. update() returns the square when exactly one new piece
    of `player`'s shape has settled on the board, and None otherwise. A piece of the other shape
    (the robot's) just becomes part of the settled picture.

    `board` is the 9 characters last accepted (None before the first settled picture).
    `message` is one line about what update() just refused or noticed, else None: it says why a
    change was not read as a move, once per problem, not once per frame. Taking every piece off
    the board starts a new game (the board goes back to empty).
    """

    def __init__(self, player='X', still=1.0):
        self.player, self.still = player, still
        self.corners = None
        self.empty = None           # top-down view of the empty board, from the first frame
        self.settled = None         # top-down view of the board as last accepted
        self.board = None           # the 9 characters as last accepted
        self.message = None
        self._last = None           # top-down view of the previous frame
        self._since = None          # when the picture last changed
        self._reported = None       # the last problem that was put in `message`

    def update(self, frame, now):
        self.message = None
        if self.corners is None:
            self.corners = find_board(frame)
            if self.corners is None:
                return None
        view = warp(frame, self.corners)
        if self.empty is None:
            self.empty = view
        last, self._last = self._last, view
        if last is None or changes(last, view) or changes(view, last) or \
                float(np.mean(np.abs(view.astype(np.int16) - last.astype(np.int16)))) > STILL:
            self._since = now
            return None
        if now - self._since < self.still:
            return None
        if self.settled is None:
            self.settled, self.board = view, read_board(self.empty, view)
            return None
        move, problem = diagnose(self.board, self.settled, view, self.empty)
        if problem:
            if self.board.count(' ') <= 7 and read_board(self.empty, view) == BLANK:
                self.settled, self.board, self._reported = view, BLANK, None
                self.message = 'Every piece was taken off the board: new game.'
            elif problem != self._reported:
                self._reported = problem
                self.message = f'Move not read: {problem}.'
            return None
        self._reported = None
        if move is None:
            return None
        square, shape = move
        self.settled = view
        self.board = self.board[:square - 1] + shape + self.board[square:]
        return square if shape == self.player else None