"""Draw the synthetic board photos in ros2_ws/src/unbeatabot/test/images/synthetic/.

    python3 tools/make_vision_images.py

Made to look like the lab board: a white sheet split into thirds by thin lines, taped to a
reddish wooden table with some glare, black foam tokens (a solid disc and a cross) whose side wall
shows. Each case is the empty board, a before and an after picture, seen at a different angle,
with different light and noise, JPEG compressed like a webcam. The real photos are in images/real/.
"""
import os

import cv2
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), '..', 'ros2_ws', 'src', 'unbeatabot', 'test', 'images', 'synthetic')
N = 600                 # the flat board (the whole sheet) is N x N pixels
CELL = N // 3
FOAM, WALL = (25, 25, 28), (45, 45, 50)

# (square, shape, robot pieces already there, tilt x, tilt y, rotation degrees, brightness gain, offset, noise)
CASES = [
    (5, 'X', {1: 'O'}, 0.00, 0.00, 0, 1.0, 0, 3),
    (1, 'O', {5: 'X'}, 0.05, 0.00, 4, 1.0, 0, 3),
    (9, 'X', {5: 'O', 1: 'O'}, 0.00, 0.08, -5, 0.8, -10, 4),
    (3, 'O', {7: 'X'}, -0.06, 0.04, 8, 1.1, 10, 4),
    (7, 'X', {}, 0.10, 0.10, -8, 0.7, 0, 5),
    (2, 'O', {4: 'X', 6: 'X'}, 0.00, 0.12, 0, 1.0, 20, 3),
    (4, 'X', {2: 'O'}, -0.10, 0.06, 6, 0.9, -20, 5),
    (6, 'O', {8: 'X'}, 0.08, -0.05, -3, 1.2, 0, 4),
    (8, 'X', {3: 'O', 5: 'O'}, 0.04, 0.10, 10, 0.6, 15, 6),
    (5, 'O', {9: 'X', 1: 'X'}, -0.05, 0.05, -10, 1.0, 0, 3),
    (None, None, {}, 0.00, 0.05, 0, 1.0, 0, 3),     # a hand-sized blob covers part of the board
]


def flat_board(pieces, case):
    img = np.full((N, N, 3), 235, np.uint8)
    for k in (1, 2):
        cv2.line(img, (k * CELL, 0), (k * CELL, N), (150, 150, 150), 2)
        cv2.line(img, (0, k * CELL), (N, k * CELL), (150, 150, 150), 2)
    for sq, shape in pieces.items():
        r, c = divmod(sq - 1, 3)
        rng = np.random.default_rng(100 * case + sq)       # a token stays put from one picture to the next
        cx, cy = c * CELL + CELL // 2 + rng.integers(-12, 13), r * CELL + CELL // 2 + rng.integers(-12, 13)
        turn = rng.uniform(0, 90)
        for colour, dy in ((WALL, 18), (FOAM, 0)):         # the side wall shows below the top face
            if shape == 'O':
                cv2.circle(img, (int(cx), int(cy + dy)), int(CELL * 0.34), colour, -1)
            else:
                for angle in (turn, turn + 90):
                    box = cv2.boxPoints(((float(cx), float(cy + dy)), (CELL * 0.72, CELL * 0.24), angle))
                    cv2.fillPoly(img, [box.astype(np.int32)], colour)
    return img


def photo(case, pieces, tx, ty, rot, gain, offset, noise, hand, rng):
    w, h = 800, 600
    table = np.full((h, w, 3), (40, 60, 125), np.uint8)
    cv2.circle(table, (60, 380), 110, (120, 130, 160), -1)        # glare on the wood
    table = cv2.GaussianBlur(table, (61, 61), 0)
    src = np.float32([[0, 0], [N, 0], [N, N], [0, N]])
    dst = np.float32([[120 + 160 * tx, 40 + 120 * ty], [680 - 160 * tx, 40 - 120 * ty + 40],
                      [680 + 40 * tx, 560], [120 - 40 * tx, 560 - 120 * ty]])
    dst = cv2.transform(dst[None], cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0))[0]
    out = cv2.warpPerspective(flat_board(pieces, case), cv2.getPerspectiveTransform(src, dst), (w, h), dst=table,
                              borderMode=cv2.BORDER_TRANSPARENT)
    if hand:
        cv2.line(out, (330, 600), (400, 320), (120, 150, 200), 110)        # a forearm reaching in
        cv2.ellipse(out, (400, 300), (90, 70), 30, 0, 360, (120, 150, 200), -1)
    out = out.astype(np.float32) * gain + offset + rng.normal(0, noise, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(4421)
    for i, (square, shape, robot, tx, ty, rot, gain, offset, noise) in enumerate(CASES):
        tag = f'{i:02d}_{square}{shape}' if square else f'{i:02d}_none'
        after = {**robot, **({square: shape} if square else {})}
        for name, pieces, hand in (('empty', {}, False), ('before', robot, False), ('after', after, square is None)):
            cv2.imwrite(os.path.join(OUT, f'{tag}_{name}.jpg'),
                        photo(i, pieces, tx, ty, rot, gain, offset, noise, hand, rng), [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(tag)


if __name__ == '__main__':
    main()
