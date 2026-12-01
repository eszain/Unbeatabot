"""Serve a Windows USB camera as an MJPEG stream for WSL.

Run this from the repository root in Windows, then pass its URL to the ROS marker
node in WSL:

    python tools/camera_stream.py --camera 1
    ros2 run unbeatabot marker_input --ros-args -p camera:=http://<windows-host>:8765/video

The server only reads the camera; it never controls the arm.  Press Ctrl-C to stop it.
"""
import argparse
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2


class Stream:
    def __init__(self, camera, width, height, focus):
        self.capture = cv2.VideoCapture(camera)
        self.capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        if focus >= 0:
            self.capture.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            self.capture.set(cv2.CAP_PROP_FOCUS, focus)
        if not self.capture.isOpened():
            sys.exit(f'Cannot open camera {camera}. Try --camera 0 or 1.')
        self.image = None
        self.error = None
        self.ready = threading.Condition()
        self.stop = threading.Event()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        """Read the USB device once, at a stable rate, regardless of HTTP clients."""
        while not self.stop.is_set():
            ok, frame = self.capture.read()
            if not ok:
                with self.ready:
                    self.error = 'The camera stopped sending frames.'
                    self.ready.notify_all()
                time.sleep(0.1)
                continue
            ok, encoded = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ok:
                with self.ready:
                    self.image = encoded.tobytes()
                    self.error = None
                    self.ready.notify_all()
            time.sleep(1 / 30)

    def jpeg(self):
        with self.ready:
            self.ready.wait_for(lambda: self.image is not None or self.error is not None, timeout=5)
            if self.image is None:
                raise RuntimeError(self.error or 'The camera did not produce a frame.')
            return self.image

    def close(self):
        self.stop.set()
        self.reader.join(timeout=1)
        self.capture.release()


def serve(stream, host, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path not in ('/', '/video'):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            try:
                while True:
                    image = stream.jpeg()
                    self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\n')
                    self.wfile.write(f'Content-Length: {len(image)}\r\n\r\n'.encode())
                    self.wfile.write(image + b'\r\n')
                    time.sleep(1 / 30)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, RuntimeError):
                pass

    server = ThreadingHTTPServer((host, port), Handler)
    print(f'Camera stream: http://{host}:{port}/video')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        stream.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', type=int, default=1, help='Windows camera device number (default: 1)')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--height', type=int, default=720)
    parser.add_argument('--focus', type=int, default=15, help='-1 leaves autofocus on')
    args = parser.parse_args()
    serve(Stream(args.camera, args.width, args.height, args.focus), args.host, args.port)


if __name__ == '__main__':
    main()
