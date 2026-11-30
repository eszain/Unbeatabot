# Markers

Every piece carries a printed ArUco marker, so one fixed camera can read the board, find the
squares in the arm's frame, and find each token and which way it is turned. The code is
`ros2_ws/src/unbeatabot/unbeatabot/markers.py`, the IDs and sizes are in `config/markers.yaml`,
and the tests are `test/test_markers.py`.

## Which marker goes where

All IDs are from OpenCV's `DICT_4X4_50`.

| IDs | Piece | Printed size | Where |
|---|---|---|---|
| 0, 1, 2, 3 | Board corners | 30 mm | Just outside the grid, next to squares 1, 3, 9 and 7. Anywhere close to the corner: `calibrate` reads where each one is. They must move with the board, so stick them to card under it or to the table if the board stays put. |
| 10 to 18 | Squares 1 to 9 | 30 mm | In the middle of each square, as close as you can: `calibrate` takes them as the square centres and says how far off each one is. An O covers it completely and an X's plus breaks it up, so either way it stops reading. |
| 20 to 29 | X tokens | 15 mm | On the 21 mm square in the middle of the plus. The marker's edges run along the plus's arms. |
| 30 to 39 | O tokens | 30 mm | Centred on top of each O (70 mm across), any way round. |

The X marker is small because the plus is only 21 mm wide in the middle. In the synthetic tests it
was missed in about 1 of 80 pictures at 1280 x 720 and never at 1920 x 1080, so use a 1080p camera.
A missed X can't be mistaken for an empty square: its square's marker is hidden, so the square reads
as covered (`?`) and the watcher waits. If it still misses, glue a 35 mm square of thin card on the middle of
the plus and use a 25 mm marker, as long as the card stays clear of where the fingers close.

Squares are numbered row by row as in the README: 1 2 3 on the first row, 1 4 7 down the first column.

## Making them

```bash
python3 tools/make_markers.py markers
```

This writes `markers/markers.pdf` and a PNG of each page. Print the PDF at 100 % ("actual size",
not "fit to page"). Then measure the 100 mm ruler at the bottom of the page: if it isn't 100 mm,
the printer scaled the page. Use matte paper, cut along the grey lines, keep the white margin
around each marker, and glue them flat.

## How it reads the board

`detect(frame)` finds the markers. Any four corner or square markers in view are enough to locate
the board, so a hand over part of it doesn't lose it. A token is on a square once that square's
own marker is hidden, so a token held over the board doesn't count yet. `read_board()` gives the
same 9-character string as `game.py`, and `MarkerWatcher` is a drop-in for `vision.MoveWatcher`
that returns the player's square once a new token has stayed put for `still` seconds.

## Calibrating: nothing measured by hand

`python3 tools/check_markers.py calibrate` sets everything up from the markers and the arm alone:

1. **The board, from the camera.** With the board empty, the camera reads the square markers (at
   least 6 of the 9). Each sits in the middle of its square, so together they give the grid, in
   squares rather than centimetres. Where each corner marker sits is read off that grid.
2. **The real size, from the arm.** You touch 4 or more markers with the closed fingertips and press
   Enter (the 4 corners when they are all in view). The arm reports where each one is in metres. That
   ties camera pixels to the arm's base frame and gives the real square size.
3. **The camera's angle, from piece tops.** Touch the marker on top of 2 to 4 pieces standing beside
   the board. See "Markers above the table" below.

It then prints what it found as checks: the square size and how even the four edges are, how level
the touched points are, how far each square marker is from the middle of its square (over 10 mm:
re-stick it) and where each corner marker is. It saves `config/marker_calibration.yaml`: the camera
link (`planes`) and the learned board (`board`). `Layout.load()` uses that board in place of
`square_size`, `corner_offset`, `x_height` and `o_height` in `markers.yaml`, which are only the
fallback before the first calibration.

Last, it offers to write the grid corners and square size into `calibration.yaml`, so `arm.py` and the
game use the same board today, before they read the markers directly. Its tray spots are not changed.

Redo it when the camera, the arm or a board marker moves. Moving the whole board is fine once the
game reads the board from the camera, as long as the corner markers move with it.

After that:
- `square_targets()` gives the 9 square centres wherever the board is put.
- `free_tokens(..., shape)` lists the robot's tokens that aren't on the board, with position and
  turn. `grip_yaws()` turns that into four tool yaws, one per quarter turn, for `wrist.choose_yaw`.
- Pieces are placed by where they stand, not by where their raised marker looks to be (below).

## Markers above the table

A piece's marker is on its top, 3 cm above the board. A camera on a tripod looking across the board
at an angle sees it shifted away from itself, by the height times how far the piece is from under
the camera over how high the camera is. In the lab that is several centimetres, enough to put a
piece on the neighbouring square, or to send the gripper beside it.

The table homography alone can't tell. Knowing where the camera is fixes it exactly: the marker lies
on the line from the camera through the table point the homography gives, so at a known height it
is at one place on that line. `calibrate` finds the camera from the piece tops you touch (each gives
one such line; the camera is where they meet). If you can't touch them, a tape-measured position is
nearly as good: 5 cm off there moves the corrected point by a millimetre or two.

With it, `Calibration`:
- `to_arm(pixel, z)` places a marker at any height correctly,
- `drop(pixel, height)` gives the pixel straight below a raised marker, where the piece stands,
- `to_pixel(x, y, z)` goes the other way.

`marker_input`, `locate_tokens`, `read_board`, `token_pose` and `free_tokens` all use it, so pieces are
put on the right square and picked where they stand. Older calibration files with no camera
still load, without the correction.

## The robot's pieces, wherever they stand

With a calibration, `marker_input` publishes `/spare_pieces`: every piece standing off the board,
with where it is in the arm's frame and which way its marker points (JSON list of
`{id, shape, x, y, z, angle}`). While that topic is up, the game manager picks the robot's piece
from there, the one nearest the square it is playing that the wrist can grip, with `arm.pick_at`.
For an X, `grasp.yaml`'s wrist angles are turned by the marker's angle, so the fingers close across
the cross's flat ends however it lies. With no publisher, it uses the tray spots as before.

## Measured on synthetic pictures

A 1920 x 1080 camera looking at the table at an angle, with blur, noise and JPEG, 11 cm squares and
tokens shaped like the real ones: square centres within 0.1 mm, tokens within 0.8 mm and 2.5 degrees. Tested with OpenCV 4.6 (Ubuntu
24.04 and ROS Jazzy) and 5.1.

## Checking it with the camera and the arm

`tools/check_markers.py` runs four steps, one at a time, from the repository root:

| Step | Needs | What it does |
|---|---|---|
| `camera` | a camera | Live view with every marker outlined and the board as read. Press q, and it lists how often each marker was read (90 % or more is OK). |
| `calibrate` | camera + arm driver | Learns the board from the square markers, then asks you to touch 4 or more markers (and optionally a piece top) with the gripper. Saves `config/marker_calibration.yaml` and offers to update `calibration.yaml`. See above. |
| `reach` | calibration | Prints where every square, corner and piece is in the arm's frame, and whether the arm can point down there at the grasp height and the approach height from `grasp.yaml` (the gripper never goes lower). Nothing moves. |
| `move` | calibration + arm driver | **Moves the arm.** Goes home, then hovers `--hover` (10 cm, at least 5 cm) above each marker, asking before every move, and asks whether it is centred. |

```bash
python3 tools/check_markers.py camera --camera 0
source ros2_ws/install/setup.bash        # for the arm steps; start kinova_gen3_node or fake_arm too
python3 tools/check_markers.py calibrate
python3 tools/check_markers.py reach
python3 tools/check_markers.py move
```

With `fake_arm` at home, type `x y z` at each calibrate prompt instead of touching, since the fake arm
can't be jogged. `--image photo.jpg` uses a photo in place of the camera.

**The camera** is opened as MJPG at 1280 x 720 with a fixed focus of 15, which suits the lab's LifeCam
Studio: uncompressed frames came out black on the laptop's USB, and its autofocus hunts on the white
board. Change them with `--width`, `--height` and `--focus` (-1 keeps autofocus). The X markers read
only about half the time at 720p in the lab, so use a 1080p camera if you have one. If the picture is
black, the script says so.

**Camera on Windows, ROS in WSL.** One program can't reach both, so save what the camera sees and
finish where ROS runs. Keep the camera and the board still in between:

```bash
python3 tools/check_markers.py calibrate --save-view view.yaml     # Windows, where the camera is
python3 tools/check_markers.py calibrate --view view.yaml          # WSL, with the arm driver running
python3 tools/check_markers.py move --view view.yaml               # reach takes --view too
```

From WSL the Windows file is under `/mnt/c/...`. Save a new view for `move` whenever pieces move.

## Still to do

These steps touch files that other issues own, so agree them in an issue first.

- **Calibration teaching:** `tools/check_markers.py calibrate` does this for now, and can fill in
  `calibration.yaml`'s corners and square size. Folding it into `teach.py` is up to #2.
- **Camera and ROS on one machine for a game:** `marker_input` needs both. On the lab laptop, attach
  the camera to WSL (for example `usbipd`) or use a Linux machine.
- **Camera input:** switch `camera_input.py` from `vision.MoveWatcher` to `markers.MarkerWatcher`.
  This is a one-line change. Owner: #4.
- **Picking anywhere:** let `Arm.pick` take a measured position and yaws instead of a fixed tray
  spot, and have the game manager pass them from `free_tokens()`. This changes how `pick()` is
  called. Owners: #3 and #5.
- **Lab value:** measure `grip_offset` (the yaw that grips an X relative to its marker) and fill it
  into `config/markers.yaml`. The square size and piece heights come from `calibrate`.
- **`calibration.yaml` still says 10 cm squares** until someone runs `teach` or lets `calibrate`
  update it. It belongs to #2, so tell eszain when it changes.
- **Real photos:** check the sizes and detection with the lab camera at its real height and angle.
