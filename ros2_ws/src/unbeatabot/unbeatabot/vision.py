"""Read the player's move from camera images. Plain OpenCV and numpy, no ROS.

The board is a white sheet taped to a darker table, split into a 3x3 grid by thin lines that run
to its edges. Square 1 is the top-left square in the camera picture and the squares run along the
rows (1 2 3 on top). Tokens are black foam: the O a solid disc, the X a cross.

The board and the camera do not move during a game, so the board is found once, on the empty
board at the start, and those corners are used for every frame after:

    corners = find_board(empty_frame)       # four outer corners in the image, or None
    square, shape = find_move(before, after, corners)
"""
import cv2
import numpy as np

SIZE = 450
CELL = SIZE // 3
INSET = 0.15            # ignore this fraction of each cell's edge: the grid lines and the warp error
CHANGED = 0.04          # a new piece covers at least this fraction of its square's inner part
NOTCH = 0.10            # a notch deeper than this times the piece's size makes it an X
STILL = 6.0             # mean grey change between frames below which the picture is still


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


def changes(before, after):
    """{square: board-sized mask of what is new there} between two top-down views.

    The overall brightness change between the two pictures is removed first, so a light being
    switched on is not a move. Only pixels that got darker count: a token is black on white.
    Each dark blob goes to the square whose inner part it covers most, because a tall token
    leans into the next square in the picture. A blob bigger than a square is a hand or the
    arm, not a token, so it goes to every square it covers and the move is not read.
    """
    shift = float(np.median(before.astype(np.int16) - after.astype(np.int16)))
    darker = before.astype(np.int16) - after.astype(np.int16) - shift
    count, blobs = cv2.connectedComponents((darker > 60).astype(np.uint8))
    inner_area = _inner(blobs, 1).size
    cover = np.array([np.bincount(_inner(blobs, sq).ravel(), minlength=count) for sq in range(1, 10)])
    masks = {}
    for blob in range(1, count):
        squares = np.flatnonzero(cover[:, blob] > CHANGED * inner_area) + 1
        if len(squares) == 0:
            continue
        if (blobs == blob).sum() < CELL * CELL:
            squares = [int(cover[:, blob].argmax()) + 1]
        for sq in squares:
            masks[int(sq)] = masks.get(int(sq), 0) | (blobs == blob).astype(np.uint8)
    return masks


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
    deepest = 0.0 if defects is None else defects[:, 0, 3].max() / 256.0
    return 'X' if deepest > NOTCH * np.sqrt(cv2.contourArea(outline)) else 'O'


def find_move(before, after, corners):
    """(square, shape) of the one new piece between two camera frames, or None if nothing or
    more than one square changed."""
    masks = changes(warp(before, corners), warp(after, corners))
    if len(masks) != 1:
        return None
    (square, mask), = masks.items()
    return square, classify(mask)


class MoveWatcher:
    """Turns a stream of frames into the player's moves.

    Feed every frame to update(frame, now). The first frame with the board in it sets the
    board's corners, so start it with the board empty and in view. The board then has to be still
    for `still` seconds before it is compared with the last settled picture, so a hand over the
    board is ignored. update() returns the square when exactly one new piece of `player`'s shape
    has settled on the board, and None otherwise. A piece of the other shape (the robot's) just
    becomes part of the settled picture.
    """

    def __init__(self, player='X', still=1.0):
        self.player, self.still = player, still
        self.corners = None
        self.settled = None         # top-down view of the board as last accepted
        self._last = None           # top-down view of the previous frame
        self._since = None          # when the picture last changed

    def update(self, frame, now):
        if self.corners is None:
            self.corners = find_board(frame)
            if self.corners is None:
                return None
        view = warp(frame, self.corners)
        last, self._last = self._last, view
        if last is None or changes(last, view) or changes(view, last) or \
                float(np.mean(np.abs(view.astype(np.int16) - last.astype(np.int16)))) > STILL:
            self._since = now
            return None
        if now - self._since < self.still:
            return None
        if self.settled is None:
            self.settled = view
            return None
        masks = changes(self.settled, view)
        if len(masks) != 1:         # nothing new, or several squares changed: a hand or the arm is there
            return None
        (square, mask), = masks.items()
        self.settled = view
        return square if classify(mask) == self.player else None
