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
  config/calibration.yaml        board corners and tray spots (taught on the real arm)
  config/grasp.yaml              heights, gripper values, wrist angles (tuned on the real arm)
  test/                          pytest tests, run by CI on every pull request
```

## How the parts talk

| From | To | How |
|---|---|---|
| keyboard or camera input node | game manager | topic `/player_move`, `std_msgs/msg/Int8`, square 1–9 |
| game manager | arm | `Arm().pick(shape, spot)`, `place(shape, square)`, `park()` in `arm.py` |
| `arm.py` | real arm or `fake_arm` | services `/set_tool`, `/get_tool`, `/set_gripper`, `/get_gripper`, `/home` (`kinova_gen3_interfaces`) |

Both input nodes publish the same message, so the game manager never knows which one is running.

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

On the lab arm (from Lab 5): `ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10`.

## Working on it

- One issue per person, one branch per issue, and each issue owns its own files (listed in the issue). Do not edit files another issue owns. Ask in the issue instead.
- `setup.py` already declares every node (`game_manager`, `keyboard_input`, `camera_input`, `teach`, `fake_arm`) and `package.xml` declares every dependency, so branches should not need to touch either.
- Open a pull request into `main`. CI builds the package in a `ros:jazzy` container and runs the tests; it must pass before merging.
