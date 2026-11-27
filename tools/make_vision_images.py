"""Draw the synthetic board photos in ros2_ws/src/unbeatabot/test/images/.

    python3 tools/make_vision_images.py

Each case is a before and an after picture of a paper board on a table, seen at an angle, with
different light and noise, JPEG compressed like a webcam. Real photos can go in the same folder
with the same names (NN_<square><shape>_before.jpg and _after.jpg, or NN_none_*.jpg for no move).
"""
import os

import cv2
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), '..', 'ros2_ws', 'src', 'unbeatabot', 'test', 'images')
N = 600                 # the flat board is N x N pixels, with a margin of paper around it
MARGIN = 60
INK = (60, 40, 30)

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


def flat_board(pieces):
    img = np.full((N, N, 3), 235, np.uint8)
    lo, hi, cell = MARGIN, N - MARGIN, (N - 2 * MARGIN) // 3
    cv2.rectangle(img, (lo, lo), (hi, hi), INK, 10)
    for k in (1, 2):
        cv2.line(img, (lo + k * cell, lo), (lo + k * cell, hi), INK, 6)
        cv2.line(img, (lo, lo + k * cell), (hi, lo + k * cell), INK, 6)
    for sq in range(1, 10):
        r, c = divmod(sq - 1, 3)
        if sq not in pieces:
            cv2.putText(img, str(sq), (lo + c * cell + 14, lo + r * cell + 34), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (170, 150, 140), 2)
    for sq, shape in pieces.items():
        r, c = divmod(sq - 1, 3)
        cx, cy, a = lo + c * cell + cell // 2, lo + r * cell + cell // 2, cell // 3
        if shape == 'X':
            cv2.line(img, (cx - a, cy - a), (cx + a, cy + a), INK, 14)
            cv2.line(img, (cx - a, cy + a), (cx + a, cy - a), INK, 14)
        else:
            cv2.circle(img, (cx, cy), a, INK, 14)
    return img


def photo(pieces, tx, ty, rot, gain, offset, noise, hand, rng):
    w, h = 800, 600
    table = np.full((h, w, 3), (150, 165, 175), np.uint8)
    src = np.float32([[0, 0], [N, 0], [N, N], [0, N]])
    dst = np.float32([[120 + 160 * tx, 40 + 120 * ty], [680 - 160 * tx, 40 - 120 * ty + 40],
                      [680 + 40 * tx, 560], [120 - 40 * tx, 560 - 120 * ty]])
    dst = cv2.transform(dst[None], cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0))[0]
    out = cv2.warpPerspective(flat_board(pieces), cv2.getPerspectiveTransform(src, dst), (w, h), dst=table,
                              borderMode=cv2.BORDER_TRANSPARENT)
    if hand:
        cv2.ellipse(out, (400, 300), (120, 70), 30, 0, 360, (120, 150, 200), -1)
    out = out.astype(np.float32) * gain + offset + rng.normal(0, noise, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(4421)
    for i, (square, shape, robot, tx, ty, rot, gain, offset, noise) in enumerate(CASES):
        tag = f'{i:02d}_{square}{shape}' if square else f'{i:02d}_none'
        after = {**robot, **({square: shape} if square else {})}
        for name, pieces, hand in (('before', robot, False), ('after', after, square is None)):
            cv2.imwrite(os.path.join(OUT, f'{tag}_{name}.jpg'),
                        photo(pieces, tx, ty, rot, gain, offset, noise, hand, rng), [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(tag)


if __name__ == '__main__':
    main()
