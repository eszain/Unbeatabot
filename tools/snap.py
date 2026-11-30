"""Save one camera frame, and a copy with the squares numbered if the board is in view.

    python3 tools/snap.py OUT.jpg [camera]

`camera` is a device number (default 1: on the lab Windows laptop 0 is the built-in webcam; on
Ubuntu the LifeCam is usually 0) or a file. Uses the same settings as the camera_input node
(MJPG 1280x720, focus 15). The numbered copy is OUT_numbered.jpg: square 1 is the top-left of
the picture, so it shows which square is which from where the camera is now.
"""
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ros2_ws', 'src', 'unbeatabot'))
from unbeatabot.camera_input import open_camera  # noqa: E402
from unbeatabot.vision import find_board  # noqa: E402


def main(out, source='1'):
    camera = open_camera(source, focus=15)
    frame, t0 = None, time.monotonic()
    while time.monotonic() - t0 < 3:            # let exposure settle
        ok, f = camera.read()
        if ok:
            frame = f
    camera.release()
    if frame is None or frame.max() == 0:
        sys.exit('No picture from the camera. Plug it straight into the laptop (not a hub) and try again.')
    cv2.imwrite(out, frame)
    corners = find_board(frame)
    if corners is None:
        print(f'saved {out}; no board found')
        return
    to_image = cv2.getPerspectiveTransform(np.float32([[0, 0], [3, 0], [3, 3], [0, 3]]), corners)
    for square in range(1, 10):
        row, col = divmod(square - 1, 3)
        x, y = cv2.perspectiveTransform(np.float32([[[col + 0.5, row + 0.5]]]), to_image)[0, 0].astype(int)
        cv2.circle(frame, (int(x), int(y)), 26, (0, 0, 255), -1)
        cv2.putText(frame, str(square), (int(x) - 10, int(y) + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    numbered = os.path.splitext(out)[0] + '_numbered.jpg'
    cv2.imwrite(numbered, frame)
    print(f'saved {out} and {numbered}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
