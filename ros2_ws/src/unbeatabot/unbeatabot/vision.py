"""Read the player's move from camera images. Plain OpenCV and numpy, no ROS.

The board is a dark square outline with a 3x3 grid on lighter paper, on a table lighter than
the ink (the table may be darker than the paper). The camera sees all of it from the player's side, so square 1 is the top-left corner in
the picture and squares run along the rows (1 2 3 on top). Tokens are drawn or cut in dark ink.

    corners = find_board(frame)             # four outer corners in the image, or None
    top_down = warp(frame, corners)         # SIZE x SIZE view, each square CELL pixels
    square, shape = find_move(before, after)
"""
import cv2
import numpy as np

SIZE = 300
CELL = SIZE // 3
INSET = 0.15            # ignore this fraction of each cell's edge: the grid lines and the warp error
CHANGED = 0.04          # fraction of a cell's inner pixels that must change to count as a new piece


def find_board(frame):
    """The board's four outer corners as float32 [[x, y]] in the order top-left, top-right,
    bottom-right, bottom-left, or None if no board-sized dark square outline is in the frame."""
    gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    # The picture has table, paper and ink. Otsu once splits off the table or the ink, depending on
    # which is darker, so split the dark part again and keep the darkest pixels: the ink.
    cut, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    dark = gray[gray < cut]
    if dark.size == 0:
        return None
    cut, _ = cv2.threshold(dark.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ink = (gray < cut).astype(np.uint8) * 255
    contours, _ = cv2.findContours(ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    biggest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(biggest) < 0.05 * gray.size:
        return None
    hull = cv2.convexHull(biggest)
    quad = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
    if len(quad) != 4:
        return None
    pts = quad.reshape(4, 2).astype(np.float32)
    s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
    return np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]], np.float32)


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
    """{square: mask of pixels that got darker} for the squares that changed between two top-down views.

    The overall brightness change between the two pictures is removed first, so a light being
    switched on is not a move. Only pixels that got darker count: a token is ink on paper.
    """
    shift = float(np.median(before.astype(np.int16) - after.astype(np.int16)))
    darker = np.clip(before.astype(np.int16) - after.astype(np.int16) - shift, 0, 255).astype(np.uint8)
    masks = {}
    for square in range(1, 10):
        mask = (_inner(darker, square) > 60).astype(np.uint8)
        if mask.mean() > CHANGED:
            masks[square] = mask
    return masks


def classify(mask):
    """'O' for a ring or a filled disc, 'X' for crossed strokes, from the mask of one new piece."""
    contours, hierarchy = cv2.findContours(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)),
                                           cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    i = max(range(len(contours)), key=lambda k: cv2.contourArea(contours[k]) if hierarchy[0][k][3] < 0 else 0)
    if hierarchy[0][i][2] >= 0:                         # the outline has a hole in it: a ring
        return 'O'
    area, hull = cv2.contourArea(contours[i]), cv2.contourArea(cv2.convexHull(contours[i]))
    return 'O' if hull > 0 and area / hull > 0.85 else 'X'     # a disc is solid, strokes of an X are not


def find_move(before, after):
    """(square, shape) of the one new piece between two camera frames, or None.

    None when the board is not found in both, nothing changed, or more than one square did.
    """
    a, b = find_board(before), find_board(after)
    if a is None or b is None:
        return None
    masks = changes(warp(before, a), warp(after, b))
    if len(masks) != 1:
        return None
    (square, mask), = masks.items()
    return square, classify(mask)


class MoveWatcher:
    """Turns a stream of frames into the player's moves.

    Feed every frame to update(frame, now). The board has to be still for `still` seconds
    before it is compared with the last settled picture, so a hand over the board is ignored.
    update() returns the square when exactly one new piece of `player`'s shape has settled
    on the board, and None otherwise. A piece of the other shape (the robot's) just becomes
    part of the settled picture.
    """

    def __init__(self, player='X', still=1.0):
        self.player, self.still = player, still
        self.settled = None         # top-down view of the board as last accepted
        self._last = None           # top-down view of the previous frame
        self._since = None          # when the picture last changed

    def update(self, frame, now):
        corners = find_board(frame)
        if corners is None:         # board hidden: wait
            self._last = None
            return None
        view = warp(frame, corners)
        moving = self._last is None or changes(self._last, view) or changes(view, self._last) or             float(np.mean(np.abs(view.astype(np.int16) - self._last.astype(np.int16)))) > 6.0
        if moving:
            self._last, self._since = view, now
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
        shape = classify(mask)
        self.settled = view
        return square if shape == self.player else None
