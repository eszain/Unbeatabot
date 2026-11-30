# Handoff: Unbeatabot lab bring-up (2026-11-30)

## Latest session addendum (2026-11-30, hand off here)

**Stop here first:** the Kinova ROS driver disappeared while lowering toward the proposed third O tray spot. `/get_tool` reports that the service is not there, so the arm's actual pose is **unknown**. Do not command another move until the owner has checked the physical arm/e-stop and restarted the driver, then run `python3 tools/arm_cli.py read`. The last confirmed high pose was over the proposed third O spot, about `(0.306, -0.249, 0.149)`; an attempted descent to `z=-0.004` did not return.

### What worked on the real arm

- Camera 0 is the LifeCam. The latest numbered board frame is `test/images/real/marker-check-after-camera-move_numbered.jpg`; all four corner markers and all nine square markers detected at 100%.
- Marker calibration was saved in the WSL workspace at `/root/unbeatabot/ros2_ws/src/unbeatabot/config/marker_calibration.yaml`, then applied to that workspace's `calibration.yaml`. Its residual warning was 8.4 mm; it is usable for the tested centre square but not a high-accuracy calibration.
- O token test: picked successfully only at the calibrated table plane, `z=-0.004`, with yaw 85. The gripper stopped around `0.855-0.870` when holding; over `0.95` is a miss. It was placed successfully on square 5 at `z=0.016`, then picked back up and returned to its original first tray position `(0.151, -0.240)`.
- Square 5 placement was owner-confirmed centred. The O is currently not held (it was returned and gripper opened before the later tray-teaching work).

### Reach / game status

- `tools/check_markers.py reach --view .../demo-view.yaml` found squares 7 and 9 cannot reach the configured approach height; do **not** begin a full real game until those positions are physically/IK verified or the layout is corrected.
- X has not had a successful physical pickup/place test. The proposal says the player chooses X or O and the robot plays the other shape, so both shapes eventually need calibration.
- Added game-end cleanup in the Windows checkout: robot tokens are tracked by their source tray spot and returned from their board squares to those same spots at game end. `test_game_manager.py` passes (78 passed, 2 skipped). This was copied into the WSL workspace and rebuilt, but remains uncommitted in the Windows checkout.

### Files / code changes in the Windows checkout

- Modified, uncommitted: `ros2_ws/src/unbeatabot/unbeatabot/arm.py`, `unbeatabot/game_manager.py`, `test/test_game_manager.py`, and `tools/check_markers.py`.
- `tools/check_markers.py` now asks for square markers 1, 3, 9, 7, 5 for camera-to-arm calibration. It prints a 5 mm residual warning but currently **saves anyway** at the owner's request.
- Earlier commits on `feature/lab-bringup`: `ee93050` (board/headless checker) and `ed56896` (selective saved-view marker-calibration workflow). The marker workflow is also copied/built in `/root/unbeatabot`.
- A clean isolated checkout of `origin/devyansh/work` is at `C:\Extra\code\courses\4421\Unbeatabot-devyansh`; its instructions are `docs/calibration_steps.md` and its saved camera view is `demo-view.yaml`. Do not merge the entire branch into `feature/lab-bringup`: it diverges and would remove current lab files.

### Resume O tray teaching after the driver is healthy

- Existing WSL tray config is stale: `[0.18,-0.26,-0.02]`, `[0.26,-0.26,-0.02]`, `[0.34,-0.26,-0.02]`, `[0.42,-0.26,-0.02]`.
- Confirmed adjusted tray spot 2 at table plane: `(0.226, -0.243, -0.004)`.
- Proposed marker-derived spots before owner adjustment: spot 1 `(0.151,-0.240)`, spot 2 `(0.223,-0.246)`, spot 3 `(0.306,-0.250)`, spot 4 `(0.390,-0.257)`. Teach/record all four at the same table-plane z only after reading the restarted arm.
- Once all are taught, set O `grasp_height: 0.0` relative to each tray position and keep O wrist yaw 85/-95. Then run a fake game before another real game.

---

For the next agent. The owner (Zain, `eszain`) is physically at the Kinova arm with a hand on the e-stop. Read the README first, then this. Branch: `feature/lab-bringup`. Pull requests go into that branch, not `main`.

**Rules from the owner:** no Co-Authored-By trailers; keep `graphify-out/`, `.claude/`, `.agents/` in `.gitignore`; run `graphify update .` after merges; owner PRs may be merged with `gh pr merge --admin` without asking; confirm before any arm move that is new in kind, and always assume a hand on the e-stop, never go below the heights listed here.

## Where we are

Working: the arm picked an X and an O and placed them (through `unbeatabot/arm.py`), the camera finds the board and reads X/O, the game manager plays whole games against `fake_arm`, 174 tests pass in ROS (Jazzy, WSL Ubuntu-24.04).

**In progress: re-calibrating the board corners.** The sheet got moved ~4.5 cm away from the arm when its lines were redrawn. Pointed with the fingertip 1 cm above the paper, owner-confirmed:

| corner | arm (x, y) m | note |
|---|---|---|
| `corner_1` (next to square 1: nearest the arm, O side, -y) | (0.233, -0.167) | confirmed |
| `corner_3` (next to square 3: nearest the arm, X side, +y) | (0.223, 0.177) | confirmed |
| `corner_7` | not measured | out of reach; was derived, now stale |

Open problems:
1. The two corners are 34.4 cm apart; the sheet is 33.5 cm by ruler. Re-point both and look straight down; one reading may be ~1 cm off.
2. With the sheet there, square 7 (x about 0.51) is at the edge of what the arm can point down at, so `test_reach.py` fails on purpose. Fix by moving the sheet ~4 cm toward the arm and re-taping, then re-point corners 1 and 3, then derive `corner_7` as corner_1 plus 33.5 cm along the board edge perpendicular to the corner_1-corner_3 line.
3. `config/calibration.yaml` has the new corner_1 and corner_3 but a stale `corner_7`. Table z is -0.02 (closed fingertips touch the paper at tool z -0.02). `square_size` is 0.1117.

After the corners: re-teach nothing else; the O tray spots are done (see below). Then fit the marker calibration (markers are not on the table yet) and run a full game.

## Axes and facts (arm base frame, metres)

- +x runs from the base across the board toward the camera; +y toward the X tokens; -y toward the O tokens.
- Tool points straight down with `theta_x theta_y = 180 0`; `theta_z` is the wrist yaw. At yaw 175 the fingers close along x; at -95 or 85 along y.
- Table at tool z -0.02. Grasp/drop at tool z 0.00 (2 cm above the table). Hover to look at corners at -0.01 (1 cm above the paper); never lower. Approach height 0.06-0.08, travel 0.15.
- Gripper: 0.0 open (reads 0.004), 1.0 closed. Closing on a foam token stops at ~0.80-0.90; on nothing it reads 0.997. Above 0.95 is a missed grasp.
- Wrist limit +-149 degrees; use `unbeatabot.wrist` (`choose_yaw`, `wrist_angle`) to pick a reachable yaw. Yaw for joint 6 = 0 is `180 + base_angle(x, y)` wrapped.
- Robot plays O (4 tokens). Tray spots, in order: (0.18,-0.26), (0.26,-0.26), (0.34,-0.26), (0.42,-0.26), z -0.02, tokens 8 cm apart along the board's O edge. Fingers must close across the row (yaw 85 or -95) or opening hits the neighbour. The 5th O is spare.
- The X is a cross; fingers must close across the flat ends of its arms. Closing 45 degrees off (into the notches) closes on nothing.
- Every `/set_tool` ended within 2.5 mm of its target. The driver returns `status: True` even when the arm aborts, so always read the pose back. Several long or low moves stopped short (once 20 cm) while reporting success.

## Driving the arm (lab laptop: Windows + WSL Ubuntu-24.04)

The arm is at 192.168.1.10 over USB-Ethernet; `ping` it first. ROS runs in WSL, the camera runs on Windows.

```bash
# WSL, terminal 1 (leave running). Source ROS and the workspace first (see README Setup).
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
# terminal 2, repo root, ROS sourced:
python3 tools/arm_cli.py read                       # pose, joints, gripper
python3 tools/arm_cli.py home                       # ALWAYS first from the folded rest pose
python3 tools/arm_cli.py grip 1.0                   # 0 open, 1 closed, waits until fingers stop
KFLOOR=-0.015 python3 tools/arm_cli.py tool 0.233 -0.167 0.15 180 0 175   # x y z tx ty tz
```

`tools/arm_cli.py tool` refuses z below `KFLOOR` (default 0.25 m), moves over 0.5 m, and exits with `STOPPED SHORT` if the arm ended more than 5 mm away. Lower `KFLOOR` deliberately per move (0.06 hover, -0.015 corner touching). The driver is gitignored (no licence): `cp -r /tmp/kinova/kinova_ws/src/kinova_gen3 ros2_ws/src/` from `YorkCFR/kinova`; it needs `kortex_api` 2.6.0.post3 (own folder on `PYTHONPATH`, protobuf 3.20.3). It uses `argparse`, so no `--ros-args`.

Gotchas:
- From the folded rest pose a Cartesian move is silently refused: run `home` first. If the arm powered off sagged (gripper beside the base near the table), do a small joint move up first (Kortex `ExecuteAction` REACH_JOINT_ANGLES, check the path with forward kinematics so it never dips). Its saved "Retract" action is the safe idle/shutdown pose; park it there before the owner powers off.
- Only one controller at a time: stop the driver before running a script that talks to Kortex directly (`SESSION_NOT_IN_CONTROL`).
- Far, low points (x above about 0.51 at z 0.06 or lower, or x 0.18 y +0.26 at z 0) are out of reach pointing down. The arm's own IK is the truth: `docs/reach_pointing_down.csv` is a 5 cm grid at z -0.05, 0, 0.06, 0.09, 0.20, 0.30 made by `tools/check_wrist_model.py` (read-only, nothing moves). The grid can miss isolated points; ask the IK with a pointing-down seed before believing a "no".

## Calibrating a corner (how we do it)

1. Estimate the corner in arm coordinates; check reach with the IK.
2. Move to 0.15, then to 0.06 above it, then lower to z -0.01 with the closed fingers (`grip 1.0` first), yaw 175.
3. The owner looks from straight above and says how far the fingertip is from the sheet's corner ("1 cm toward the camera", "toward the X row"). Move by that amount (x toward the camera is +x; toward the X row is +y), repeat until "exactly over it".
4. Record the arm's final (x, y). The camera cannot judge this by itself (parallax: a fingertip 1-2 cm above the paper looks shifted); use the owner's eye, or the camera-and-fit method below.

Camera-and-fit method (what `camcal.py` did, not in the repo): fingertip at four spots at two heights, find it in each frame, follow the vertical down to the table, fit paper to arm with an affine map. It gave a 12-20 mm leftover error because the fingertip detection is not precise; the owner's eye from above was better.

## The camera (Microsoft LifeCam Studio, on a tripod facing the arm across the board)

- Settings that work: MJPG, 1280x720, autofocus off, focus 15. Raw 1080p or uncompressed video comes out black on this USB. Autofocus hunts on the white sheet and goes blurry.
- Windows device numbers change. Identify the LifeCam as the camera whose `cap.get(cv2.CAP_PROP_FOCUS) != -1` (the laptop's own webcam reports -1). It has been 1, then 0. **Never save a frame without checking which camera it is**: once a frame from the laptop webcam showed a person; it was deleted.
- It stops sending frames after being opened and closed many times. Keep one handle open; unplug and replug into the laptop directly (not a hub) to recover.
- Use the repo code: `unbeatabot.camera_input.open_camera(index, focus=15)`, `tools/snap.py OUT.jpg [camera]` (saves a frame and a copy with squares numbered; its default camera index 1 may now be the laptop webcam, so pass 0), `tools/record_moves.py OUT_DIR [camera] [minutes]`.
- `vision.find_board` finds the white sheet (whiteness = brightness minus 2x saturation, then closing across bold grid lines and opening over tape). Square 1 is the top-left of the camera picture, so the numbering follows the camera. Board found once on the empty board and kept.
- Tokens are black foam. X vs O is by the deepest convexity notch (X about 0.17-0.21, O under 0.05, cutoff 0.10).

## Markers (not placed yet)

Devyansh's ArUco work is in `docs/markers.md`, `markers.py`, `marker_input`, `tools/check_markers.py`, `tools/make_markers.py`. The owner will place the printed markers later. Before using them:
1. Swap markers ID 3 and ID 16 (3 sits in square 7; 16 is by it).
2. Stick the X markers (20-29) on the X tokens, O markers (30-39) on the O tops; remove loose spares from the camera's view.
3. `config/marker_calibration.yaml` is for the old camera position and board: refit with the camera fixed. `tools/check_markers.py camera` crashes on OpenCV without a GUI and its `Camera` asks for raw 1080p; wrap or fix them (see `progress.md`).
4. `config/markers.yaml` `square_size` should be 0.1117.

## Running a game

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false player:=X          # robot plays O; keyboard in another terminal: ros2 run unbeatabot keyboard_input
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=camera camera:=0   # camera reads the player's move
ros2 launch unbeatabot unbeatabot.launch.py input:=markers                 # after markers are placed
```

Test everything first with `fake:=true` (`fake_arm`, `time_scale` parameter to speed it). If the robot fails a pick or place it asks for help; the person fixes it and runs `ros2 topic pub --once /resume std_msgs/msg/Empty`. A real game has not been played on the real arm yet. A pick-and-place test: `arm.pick('O', 0)` then `arm.place('O', 5)` then `arm.park()` with `arm.homed = True` worked, but the O landed 5 cm short of square 5 because the sheet had moved.

## Tests and tooling

`cd ros2_ws && colcon build --symlink-install && colcon test --packages-select unbeatabot`; plain modules also run with `python -m pytest ros2_ws/src/unbeatabot/test -p no:anyio` on Windows. `test_reach.py` checks every board square and tray spot (at the grasp height and the approach height) is inside the arm's reach grid; it currently fails for square 7 (see above). `tools/make_vision_images.py` regenerates the synthetic photos; real photos still need to go in `test/images/real/` (issue #23).

## Team and issues

Open: #2 (hardware bring-up, owner), #11 (table height / real layout), #22-#24 are merged via PRs #25, #26. Sarthak (`25Sarthakv`) game flow, Thao Nhi (`phamnhi1151`) camera, Devyansh (`Devyansh2808`) game view and markers (branch `devyansh/work`). Update `progress.md` at the end of a session, commit, push `feature/lab-bringup`.

## Next steps, in order

1. Fix the sheet (move toward the arm ~4 cm, re-tape), re-point `corner_1` and `corner_3` (1 cm above paper, owner confirms from above), set `corner_7`, update `calibration.yaml`, make `test_reach.py` pass.
2. Pick an O from spot 1 and place it on square 5 again; it should land in the middle. Tune `grasp_height` in `config/grasp.yaml` (O value is still a guess).
3. Re-teach/check the X side if the robot is ever to play X (needs 5 spots).
4. Place markers, refit marker calibration, try `input:=markers`.
5. Play a full game with the keyboard, then with the camera. Record real photos for #23.
6. Park the arm in its Retract pose before the owner shuts down.
