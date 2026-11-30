# Markers

Every piece carries a printed ArUco marker, so one fixed camera can read the board, find the
squares in the arm's frame, and find each token and which way it is turned. The code is
`ros2_ws/src/unbeatabot/unbeatabot/markers.py`, the IDs and sizes are in `config/markers.yaml`,
and the tests are `test/test_markers.py`.

## Which marker goes where

All IDs are from OpenCV's `DICT_4X4_50`.

| IDs | Piece | Printed size | Where |
|---|---|---|---|
| 0, 1, 2, 3 | Board corners | 30 mm | Just outside the grid, next to squares 1, 3, 9 and 7. Each centre is `corner_offset` (35 mm) out from the grid's outer corner along both edges. |
| 10 to 18 | Squares 1 to 9 | 30 mm | Centred in each square. An O covers it completely and an X's plus breaks it up, so either way it stops reading. |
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

## How it finds things in the arm's frame

A `Calibration` turns camera pixels into the arm's base frame. It is fitted once:

1. With the camera fixed, touch the centre of at least 4 table-level markers with the gripper (the
   corner markers work) and read `/get_tool`. That gives the table plane.
2. Optionally, put tokens at 4 spots and touch the centre of their top markers. That gives a second
   plane at token height, which removes the error from the marker on top of a token sitting higher
   than the table (in the test camera, about 3 mm at 2 cm high). `x_height` and `o_height` in
   `config/markers.yaml` say how high each token's marker is.
3. `Calibration.fit((z_table, pairs), (z_top, pairs))` then `save()`.

After that:
- `square_targets()` gives the 9 square centres wherever the board is put, so the board corners
  don't need teaching again.
- `free_tokens(..., shape)` lists the robot's tokens that aren't on the board, with position and
  turn. `grip_yaws()` turns that into four tool yaws, one per quarter turn, for `wrist.choose_yaw`.
- Refit only when the camera or the arm moves.

## Measured on synthetic pictures

A 1920 x 1080 camera looking at the table at an angle, with blur, noise and JPEG, 11 cm squares and
tokens shaped like the real ones: square centres within 0.1 mm, tokens within 0.8 mm and 2.5 degrees. Tested with OpenCV 4.6 (Ubuntu
24.04 and ROS Jazzy) and 5.1.

## Checking it with the camera and the arm

`tools/check_markers.py` runs four steps, one at a time, from the repository root:

| Step | Needs | What it does |
|---|---|---|
| `camera` | a camera | Live view with every marker outlined and the board as read. Press q, and it lists how often each marker was read (90 % or more is OK). |
| `calibrate` | camera + arm driver | Records the board markers, then asks you to touch each one's centre with the gripper and press Enter. Saves `config/marker_calibration.yaml`. |
| `reach` | calibration | Prints where every square, corner and piece is in the arm's frame, and whether the arm can point down at it and above it. Nothing moves. |
| `move` | calibration + arm driver | **Moves the arm.** Goes home, then hovers `--hover` (10 cm, at least 5 cm) above each marker, asking before every move, and asks whether it is centred. |

```bash
python3 tools/check_markers.py camera --camera 0
source ros2_ws/install/setup.bash        # for the arm steps; start kinova_gen3_node or fake_arm too
python3 tools/check_markers.py calibrate
python3 tools/check_markers.py reach
python3 tools/check_markers.py move
```

With `fake_arm` at home, type `x y z` at each calibrate prompt instead of touching, since the fake arm
can't be jogged. `--image photo.jpg` runs `camera` or `reach` on a photo.

## Still to do

These steps touch files that other issues own, so agree them in an issue first.

- **Calibration teaching:** `tools/check_markers.py calibrate` does this for now. Folding it into
  `teach.py` is up to #2.
- **Camera input:** switch `camera_input.py` from `vision.MoveWatcher` to `markers.MarkerWatcher`.
  This is a one-line change. Owner: #4.
- **Picking anywhere:** let `Arm.pick` take a measured position and yaws instead of a fixed tray
  spot, and have the game manager pass them from `free_tokens()`. This changes how `pick()` is
  called. Owners: #3 and #5.
- **Lab value:** measure `grip_offset` (the yaw that grips an X relative to its marker) and fill it
  into `config/markers.yaml`. `square_size` (11 cm) and the token heights (3 cm) are measured.
- **`calibration.yaml` still says 10 cm squares.** It belongs to #2, so ask eszain to change
  `square_size` to 0.11 there too, or `board.py` will place pieces 1 cm off per square.
- **Real photos:** check the sizes and detection with the lab camera at its real height and angle.
