# Progress: where we stopped (2026-11-27, lab session)

The arm and camera are off. Two branches hold today's work:

- `feature/lab-bringup` (commit `c398fec`) has the measured board, the reach map and the lab tools.
- This branch (`devyansh/work`) has the marker code and the marker calibration fitted today.

## Board calibration: done (on `feature/lab-bringup`)

| | Arm base frame (m) | How |
|---|---|---|
| `corner_1` (next to square 1: arm side, O side) | (0.188, -0.167) | pointed at with the closed fingertip 1 cm above the paper, checked from straight above and by camera |
| `corner_3` (next to square 3: arm side, X side) | (0.168, 0.167) | same |
| `corner_7` (next to square 7: camera side, O side) | (0.522, -0.147) | worked out from the 33.5 cm square; out of the arm's reach pointing down |
| table | z -0.02 | the closed fingertips touch the paper at tool z -0.02 |

- **Sheet size:** a 33.5 cm square by ruler, so the squares are 11.17 cm. The two pointed corners are 33.46 cm apart, which checks out.
- **Turn:** the board sits 3.4 degrees turned from the arm's axes.
- **Out of reach:** the far corners. Pointing down, the arm reaches about x 0.51 along that edge. The far squares' centres (x about 0.46) are reachable.
- **Reach map:** `docs/reach_pointing_down.csv` gained a z 0.06 layer, the approach height over the board, from the arm's own IK. One isolated miss at (0.25, 0.15, 0.06) came from a bad starting guess for the IK; asked again on 2026-11-30 from a pointing-down guess, the arm confirms it is reachable.

## Markers: detection and calibration (this branch)

- **Detection:** read with the LifeCam at 1280x720 over 20 frames.
  - All 4 corner markers and all 9 square markers: 100%.
  - O markers 31, 32, 33, 39: 100%.
  - X marker 27: 50% (weak). The X markers are small at 720p.
- **Calibration:** `ros2_ws/src/unbeatabot/config/marker_calibration.yaml` was fitted with `Calibration.fit` from the 9 square markers at the measured square centres (table z -0.02). The worst point is 4.5 mm off.
  - This did not touch each marker with the gripper as `docs/markers.md` describes. The square markers already agreed with the pointed corners within 5 mm, so their positions were used directly.
  - **Refit it whenever the camera or the board moves.** The camera now sits on its tripod facing the arm across the board.
- **`reach` step:** its square positions match the measured board within 5 mm. It says squares 1, 3 and 4 "cannot point down", but those are false alarms (see the code list below).

### To fix on the table

1. **Swap markers ID 3 and ID 16.** ID 3 is sitting in square 7, and ID 16 is at the corner next to square 7.
2. **Put the X markers (IDs 20, 24, 27, 28, 29) on the X tokens.** Right now they lie loose on the table.
3. **Take the loose spares out of the camera's view** (IDs 30 and 36, and one more). They read as O tokens.
4. **The fifth O token's marker isn't read.** It is the big one at the left edge of the picture.
5. **The corner markers are not where `corner_offset` says.** That setting expects 35 mm out from the corner along both edges. They actually sit about 2.5 cm out to the side and about 2.5 cm in along the edge. For example, ID 0 is at (0.215, -0.190), while `corner_1` is at (0.188, -0.167). Either move them, or change how `markers.py` uses `corner_offset`.

### To fix in the code

1. **`tools/check_markers.py camera` crashes on OpenCV without window support** (pip OpenCV on the Windows laptop): `cv2.destroyAllWindows()` runs even with `--no-window`.
2. **`check_markers.Camera` gets black frames on the laptop.** It asks for uncompressed 1920x1080, which the laptop's USB can't carry. Use MJPG at 1280x720, as `camera_input.open_camera` on `feature/lab-bringup` does.
3. **`calibrate` needs the camera and ROS in one process.** On the laptop the camera is on Windows and ROS is in WSL, so it was done today with scratch scripts that call `look()` and `Calibration.fit` directly.
4. **`reach` checks reach at the marker height, i.e. the table.** Against the reach grid, which leans on the safe side, that gives false "cannot point down" results. The gripper only goes down to 2 cm above the table, so check there, as `test_reach.py` does on `feature/lab-bringup`.
5. **`config/markers.yaml`:** `square_size` should be 0.1117 (33.5 / 3), not 0.11.
6. **This branch starts from `main`.** Merge `feature/lab-bringup` into it before opening a pull request; pull requests go into `feature/lab-bringup`.

## Other things learned today

- **First pick and place worked:** the arm took an X from (0.338, 0.291) and put it on square 5. The fingers have to close across the X's flat ends; 45 degrees off, into the notches, closed on nothing.
- **Arm aborts look like success:** the arm sometimes stops part-way through a move and still reports success.
  - Examples: a long low move at x 0.19 straight past the base, and once Home to (0.30, 0, 0.25).
  - `tools/arm_cli.py` now stops when a move ends more than 5 mm short.
- **The LifeCam needs MJPG at 1280x720 and focus 15.** It stopped sending frames after being opened and closed several times. Keep one handle open; replugging it fixes it.

## 2026-11-30 check

- **Arm:** on and ready (no fault), but it sagged when it was powered off at Home: the tool is next to the base at z -0.032, tilted 21 degrees. Bring it up with a supervised move before anything else.
- **Camera:** works (sharp, 1280x720 MJPG), but it has moved. The near edge of the board is cut off at the bottom of the picture, so the near corner markers wouldn't be seen. The picture is also overexposed (the pen grid lines wash out). Re-aim it to see the whole sheet plus a margin, then refit the marker calibration (the one on this branch is for the old camera position).
- **Markers:** not placed yet.

## Next

1. Fix the markers on the table (list above), then run `check_markers.py camera` again.
2. Refit the marker calibration if the camera has moved.
3. Try grasping an O.
4. Either measure the tray spots, or switch `Arm.pick` to marker positions (`free_tokens`).
5. Run `arm.py` pick and place with the measured `calibration.yaml` on the real arm.
