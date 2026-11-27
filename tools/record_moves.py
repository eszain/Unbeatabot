"""Save a camera frame every time the board settles after a change, to collect real test photos.

    python3 tools/record_moves.py OUT_DIR [camera] [minutes]

Start it with the board empty: the first settled frame is saved as OUT_DIR/empty.jpg. Then place
tokens one at a time and take your hand away each time. Every new settled picture is saved as
OUT_DIR/NN.jpg and the move vision.py reads from the previous one is printed, so you can see
straight away if it gets one wrong. Rename the pairs to NN_<square><shape>_before/after.jpg for
test/images/real/. `camera` is a device number (default 0) or a file; focus is fixed at 15.
Needs only OpenCV and the unbeatabot package on the path, not ROS.
"""
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ros2_ws', 'src', 'unbeatabot'))
from unbeatabot.camera_input import open_camera  # noqa: E402
from unbeatabot.vision import STILL, changes, classify, find_board, warp  # noqa: E402
import numpy as np  # noqa: E402


def main(out, source='0', minutes='15'):
    os.makedirs(out, exist_ok=True)
    camera = open_camera(source, focus=15)
    corners = last = settled = since = None
    count, end = 0, time.monotonic() + 60 * float(minutes)
    while time.monotonic() < end:
        ok, frame = camera.read()
        if not ok or not str(source).isdigit():
            time.sleep(0.1)         # a file plays at 10 frames a second, like the camera node reads
        if not ok:
            continue
        if corners is None:
            corners = find_board(frame)
            if corners is None:
                continue
            print('board at', corners.round().astype(int).tolist(), flush=True)
        view, now = warp(frame, corners), time.monotonic()
        if last is None or changes(last, view) or changes(view, last) or \
                float(np.mean(np.abs(view.astype(np.int16) - last.astype(np.int16)))) > STILL:
            last, since = view, now
            continue
        last = view
        if now - since < 1.0:
            continue
        if settled is None:
            cv2.imwrite(os.path.join(out, 'empty.jpg'), frame)
            settled = view
            print('saved empty.jpg: place the first token', flush=True)
            continue
        masks = changes(settled, view)
        if not masks:
            continue
        name = f'{count:02d}.jpg'
        cv2.imwrite(os.path.join(out, name), frame)
        read = {sq: classify(m) for sq, m in masks.items()}
        print(f'saved {name}: changed squares {read}' if len(read) == 1 else
              f'saved {name}: {len(read)} squares changed {read}, not read as a move', flush=True)
        settled, count = view, count + 1
    camera.release()


if __name__ == '__main__':
    main(*sys.argv[1:4])
