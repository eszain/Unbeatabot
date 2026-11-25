# Arm bring-up and tests

Lab procedure and results for the real Kinova Gen3 Lite (issue #2). The proposal's targets are 9/10 for picks and places, and 8/10 for full games with nobody stepping in.

Use slow motion near the board, keep a hand on the e-stop, and never move the arm with the placeholder values in `config/calibration.yaml`.

## Lab laptop setup

Tested on Ubuntu 24.04 with ROS 2 Jazzy (Python 3.12) without an arm: the driver loads and stops only at the network connection. Kinova's plain `pip install` of the wheel does not work there, because Ubuntu blocks system-wide pip installs and the wheel pins `protobuf==3.5.1`, which is too old for Python 3.12. So the API goes into its own folder with protobuf 3.20.3:

```bash
sudo apt install python3-deprecated
curl -fsSLO https://artifactory.kinovaapps.com:443/artifactory/generic-public/kortex/API/2.6.0/kortex_api-2.6.0.post3-py3-none-any.whl
python3 -m pip install --target ~/kortex --no-deps kortex_api-2.6.0.post3-py3-none-any.whl protobuf==3.20.3
```

Build the workspace with `kinova_gen3` as in the README. Connect the laptop to the arm by Ethernet with a static address such as `192.168.1.11/24` (the arm is `192.168.1.10`).

### Lab computers (Ubuntu 22.04, ROS 2 Humble)

The lab machines (checked on `rob05`) run Humble with Python 3.10, and already have `kortex_api 2.6.0.post3` installed system-wide with protobuf 3.20.0. So skip the `~/kortex` folder and the `PYTHONPATH` line below. Source `/opt/ros/humble/setup.bash` instead of Jazzy. The whole workspace builds there with `colcon build --symlink-install`, and `kinova_gen3_node` connects to the arm and answers `/get_tool`, `/get_gripper` and `/get_joints` (tested 2026-11-25).

The arm connects by USB. A minute or so after it is switched on, an `enx...` network interface appears and the arm gives the computer an address by DHCP (`192.168.1.49` on `rob05`), so no static address is needed. Check with `ping 192.168.1.10`. If `ip -br addr` shows no `192.168.1.x` address, the arm is off, still booting, or not plugged into that computer.

The lab machines are on ROS domain 0 with `ROS_LOCALHOST_ONLY=0`, so every computer in the lab sees every other computer's nodes. Another group's `/set_tool` call could move your arm, and your `teach` could read their arm. Pick a domain number nobody else uses and set it in **every** terminal, the driver's included:

```bash
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
```

## Driver behaviour

- `/set_tool` waits up to 20 s for the move, and returns `status: true` even when the arm aborts it (for example an unreachable pose). Check the pose with `/get_tool` afterwards.
- `/set_gripper` returns as soon as the command is sent, while the fingers are still moving. `fake_arm` does the same.
- `/get_gripper` is in the same 0 (open) to 1 (closed) units as `/set_gripper`. Fully open reads slightly below 0 (`-0.0008`).
- `/home` runs the arm's saved "Home" action.
- Tool positions are in metres and angles in degrees.

## Each session

Start the driver, then use a second terminal for everything else (`source install/setup.bash` in each one):

```bash
export PYTHONPATH=$HOME/kortex:$PYTHONPATH
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
```

Do not add `--ros-args` to that line: the driver reads its own arguments with argparse and rejects anything it does not know.

### 1. Teach the board and tray

Redo this whenever the board or tray moves.

```bash
ros2 run unbeatabot teach
```

It asks for the square size (measure one square with a ruler), then for each corner and tray spot. Jog the gripper so it points straight down with the closed fingertips on the mark, then press Enter. Type `s` to keep a point you do not need to redo. It warns if the corners disagree with the ruler by more than 1 cm or the board edges are more than 3 degrees off square. Commit the new `calibration.yaml` once it looks right.

### 2. Measure the gripper

```bash
ros2 run unbeatabot teach --gripper
```

Only the fingers move. It opens and closes them empty, then on an O and on an X that you hold between them, pressing Enter before each move. `/set_gripper` returns before the fingers stop (Kinova's own example sleeps 1 s after each command), so it polls `/get_gripper` until the reading holds still. It then prints rows for the Gripper table below and suggested values for `config/grasp.yaml`:

- `gripper_open`: a little wider than the wider token (0.1 more open than where the fingers stop on it).
- `gripper_closed`: past the narrower token (0.1 past it), so the fingers squeeze both with low force.
- `missed_grasp`: halfway between "closed on the narrower token" and `gripper_closed`. `arm.py` closes to `gripper_closed`, so an empty grasp stops there, not at fully closed. A threshold halfway to fully closed would be above where an empty grasp stops, and every miss would look like a held token.

Treat the suggestions as starting points. Put them in `grasp.yaml`, then check with a few picks in step 4 that a held token reads below `missed_grasp` and an empty close reads above it. To check single values by hand:

```bash
ros2 service call /set_gripper kinova_gen3_interfaces/srv/SetGripper "{value: 0.0}"
ros2 service call /get_gripper kinova_gen3_interfaces/srv/GetGripper
```

### 3. X wrist angle and heights

Jog the gripper over an X on the tray until the fingers line up with its notches and read `theta_z`:

```bash
ros2 service call /get_tool kinova_gen3_interfaces/srv/GetTool
```

Set `X.wrist_angles` to that angle plus 0, 90, 180 and 270 degrees, written between -180 and 180. Lower onto a token by hand to tune `grasp_height`, and check that `approach_height` clears the tallest token on the board.

### 4. Picks and places (needs the pick-and-place issue)

Ten picks and places per shape, cycling through the tray spots and squares. A trial passes when the token is picked on the first or second try and ends up inside its square without moving other tokens.

### 5. Full games (needs the game manager issue)

Ten games with keyboard input, alternating who plays X. A game passes if it finishes without anyone touching the arm or the tokens.

## Results

### Gripper

| Measurement | `/get_gripper` | Seconds to settle | Notes |
|---|---|---|---|
| fully open (`0.0`) | | | |
| fully closed (`1.0`) | | | |
| closed on an O | | | |
| closed on an X | | | |

### Picks and places

| Date | Shape | Tray spot | Square | Tries | Pass | Notes |
|---|---|---|---|---|---|---|

### Full games

| Date | Player | Winner | Interventions | Pass | Notes |
|---|---|---|---|---|---|
