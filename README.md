# Unbeatabot

A Kinova Gen3 Lite arm that plays tic-tac-toe against a person on a real board (EECS 4421 project).
The player places a piece and enters the square. The robot then picks its move with minimax, takes one of its foam tokens from a tray, and places it on that square.

## Layout

```
ros2_ws/src/unbeatabot/          ROS 2 Jazzy package (ament_python)
  unbeatabot/game.py             board rules and minimax (plain Python)
  unbeatabot/board.py            square centres from the three taught corners (plain Python)
  unbeatabot/arm.py              pick / place / park on the arm (interface, issue: pick-and-place)
  unbeatabot/fake_arm.py         stand-in for the arm's services, for working at home
  unbeatabot/vision.py           find the board, read the new piece, X or O (plain OpenCV)
  unbeatabot/camera_input.py     camera node: publishes the player's move on /player_move
  unbeatabot/markers.py          read the board and pieces from ArUco markers; camera-to-arm calibration
  unbeatabot/marker_input.py     marker node: publishes /board_state and the robot's /spare_pieces
  unbeatabot/game_view.py        the game screen: shows /game_state, play by clicking
  config/calibration.yaml        board corners and tray spots (taught on the real arm)
  config/grasp.yaml              heights, gripper values, wrist angles (tuned on the real arm)
  test/                          pytest tests, run by CI on every pull request
tools/arm_cli.py                 drive the real arm by hand, one guarded command at a time
tools/snap.py                    one camera frame, plus a copy with the squares numbered
tools/record_moves.py            save a frame each time the board settles (real test photos)
docs/arm_tests.md                everything measured on the arm so far
```

## Current state (branch `feature/lab-bringup`, 2026-11-27)

**Done in the lab:** the arm picked a foam X from beside the board and placed it on square 5, driven by hand with `tools/arm_cli.py`. `vision.py` reads the real board and told all 9 real tokens apart (X or O) in a still photo. Everything else in the game loop has only run against `fake_arm` so far.

### Lab setup

- **Board:** a white sheet taped flat, split into thirds by pen lines that run to its edges. The sheet's edge is the board's edge.
- **Camera:** Microsoft LifeCam Studio on a tripod, facing the arm across the board.
  - **Square numbering:** square 1 is the top-left square in the camera picture, next to the arm on the O side. The numbering follows the camera, so if the camera moves, check it again with `tools/snap.py`.
  - **Settings:** manual focus 15 with autofocus off, because autofocus hunts on the plain white sheet. Compressed (MJPG) 1280x720, because uncompressed video comes out black on the laptop's USB.
  - **Device number:** on the Windows laptop it is device 1 (0 is the built-in webcam). Plug it straight into the laptop. After being moved it once stopped opening until it was replugged.
- **Tokens:** black foam, thick and soft. The X is a cross and the O a disc. In the photos they lean into the next square because they are tall, and `vision.py` allows for that. Right now the O's sit on the arm's -y side of the board and the X's on its +y side.

### Arm facts measured (base frame, metres)

- **Axes:** +x runs from the base across the board toward the camera, and +y toward the X side.
- **Pointing down:** `tool x y z 180 0 yaw`. At yaw 175 the fingers close along x; at yaw -95 they close along y.
- **Heights:** the table is at tool z **-0.02**; at z 0.06 the fingertips are 8 cm above the paper. Grasp and drop at tool z **0.00**, which is 2 cm above the table.
- **Board:** centre (square 5) at about **(0.343, 0.00)**, squares about 10 cm. This was estimated from the camera and one point checked by eye, so it is good to about 2 cm and is **not taught**.
- **Token picked:** the X was taken from **(0.338, 0.291)**.
- **Gripper:**
  - Open is 0.0, which reads 0.004.
  - Closing (1.0) on the X stopped at **0.90** and held through the carry.
  - Closing on nothing reads 0.997, so above 0.95 means a missed grasp.
  - The fingers must close **across the flat ends of the X's arms**. A first try turned 45 degrees, into the notches between the arms, and closed on nothing.
- **Accuracy:** every `/set_tool` ended within 2.5 mm of its target. Home from the folded rest pose takes about 5 s.

`config/grasp.yaml` holds these gripper and X values. `config/calibration.yaml` holds the estimated board (marked as not taught); its tray spots are still placeholders.

### Driving the arm by hand (lab laptop)

Keep a hand on the e-stop for every move.

```bash
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10          # terminal 1
python3 tools/arm_cli.py home                                   # terminal 2, always first from rest
python3 tools/arm_cli.py tool 0.338 0.291 0.12 180 0 -95        # above the X, fingers across its arms
python3 tools/arm_cli.py grip 0.0                               # open
KFLOOR=-0.005 python3 tools/arm_cli.py tool 0.338 0.291 0.00 180 0 -95   # down to grasp height
python3 tools/arm_cli.py grip 1.0                               # close: ~0.90 holding, ~0.997 missed
python3 tools/arm_cli.py tool 0.338 0.291 0.15 180 0 -95        # lift
python3 tools/arm_cli.py tool 0.343 -0.001 0.15 180 0 -95       # over square 5
KFLOOR=0.005 python3 tools/arm_cli.py tool 0.343 -0.001 0.01 180 0 -95   # lower
python3 tools/arm_cli.py grip 0.0                               # let go, then lift and `home`
```

### Next

1. **Teach the board:** run `ros2 run unbeatabot teach` with the board's corners and the robot's token spots (the tray), then replace the estimates in `calibration.yaml`.
2. **Try an O:** the O is wider, so check that it fits the open gripper and set its `grasp_height`.
3. **Run `arm.py` on the real arm** for a pick and a place, then a full game with `keyboard_input`.
4. **Real camera tests:**
   - Record real moves with `tools/record_moves.py` into `test/images/real/`. The vision test so far has only seen synthetic before/after pairs.
   - Then run `camera_input` in place of `keyboard_input`.

## How the parts talk

| From | To | How |
|---|---|---|
| keyboard or camera input node | game manager | topic `/player_move`, `std_msgs/msg/Int8`, square 1–9 |
| game manager | arm | `Arm().pick(shape, spot)`, `place(shape, square)`, `park()` in `arm.py` |
| `arm.py` | real arm or `fake_arm` | services `/set_tool`, `/get_tool`, `/set_gripper`, `/get_gripper`, `/home` (`kinova_gen3_interfaces`) |
| game manager | game view, anyone | topic `/game_state`, `std_msgs/msg/String`, JSON (below), sent on every change |
| camera input | game manager, game view | topic `/board_state`, `std_msgs/msg/String`, 9 characters, each `X`, `O` or a space (as in `game.py`), sent each time the board settles |
| marker input (with a marker calibration) | game manager | topic `/spare_pieces`, `std_msgs/msg/String`, JSON list of `{id, shape, x, y, z, angle}`: the pieces standing off the board, in the arm's frame. While it is up, the robot picks from these instead of the tray (`docs/markers.md`) |
| game view, terminal | game manager | topic `/new_game`, `std_msgs/msg/Empty`: start another game once the board is cleared |

Both input nodes publish the same message, so the game manager never knows which one is running.

`/game_state` is one JSON object. Add keys if you need to; do not rename or remove these:

```json
{"board": "X O  X   ", "player": "X", "robot": "O", "state": "PLAYER_TURN",
 "robot_target": 5, "message": "Your turn (X): place your token, then enter its square.",
 "result": null, "score": {"player": 0, "robot": 0, "draw": 0}}
```

`state` is a `State` name from `game_manager.py`. `robot_target` is the square the robot is playing, or null. `result` is null until the game ends, then `"player"`, `"robot"` or `"draw"`. `message` is the line the game manager last logged for the player.

Squares are numbered row by row: 1 2 3 is the first row and 1 4 7 is the first column. Calibration uses the outer corners next to squares 1, 3 and 7, so put a number in each square on the real board and keep that layout for the camera too.

## Setup (Ubuntu 24.04, ROS 2 Jazzy)

```bash
cd ros2_ws/src
git clone --depth 1 https://github.com/YorkCFR/kinova /tmp/kinova
cp -r /tmp/kinova/kinova_ws/src/kinova_gen3_interfaces .      # everyone
cp -r /tmp/kinova/kinova_ws/src/kinova_gen3 .                 # only on the lab laptop (needs kortex_api)
cd ..
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
colcon test --packages-select unbeatabot && colcon test-result --verbose
```

The Kinova packages are gitignored because the YorkCFR repo has no licence.
The plain-Python modules (`game.py`, `board.py`) can be tested on any OS: `cd ros2_ws/src/unbeatabot && python -m pytest test`.

Without the arm:

```bash
ros2 run unbeatabot fake_arm                          # serves the arm's services
ros2 run unbeatabot fake_arm --ros-args -p token_stop:=1.0   # every grasp misses
```

## Play in a browser

The browser app lives in [`web/`](web/). It has a complete demo mode, so it can be tried without ROS or hardware:

```bash
cd web
pnpm install
pnpm dev
```

Open <http://localhost:3000/play>, choose **Demo**, then connect. The page shows the saved board layout,
the game state, score and sound controls.

For the real robot, start the game and its local HTTP bridge in a WSL terminal after sourcing the workspace:

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers web:=true
```

Then choose **Real robot** on the play page and connect to `http://localhost:8780`. The bridge accepts
requests only from the local web app and is not a substitute for the arm's e-stop or operator supervision.
If the board or camera has moved, recalibrate it first using [the calibration guide](docs/calibration_steps.md).

On the lab arm (from Lab 5): `ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10`.

## Working on it

- One issue per person, one branch per issue, and each issue owns its own files (listed in the issue). Do not edit files another issue owns. Ask in the issue instead.
- `setup.py` already declares every node (`game_manager`, `keyboard_input`, `camera_input`, `teach`, `fake_arm`, `game_view`) and `package.xml` declares every dependency, so branches should not need to touch either.
- While the lab bring-up is going on, branch from `feature/lab-bringup` and open your pull request into `feature/lab-bringup`, not `main`. It reaches `main` from there.
- CI builds the package in a `ros:jazzy` container and runs the tests on every pull request; it must pass before merging. Merge `feature/lab-bringup` into your branch now and then to pick up the latest calibration.
