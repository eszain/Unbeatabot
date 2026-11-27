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

- `/set_tool` waits up to 20 s for the arm to stop, and returns `status: true` even when the arm refuses the move or cuts it short. Always check the pose with `/get_tool` afterwards. A move takes about 0.6 s plus 7 s per metre (5 cm took 0.9 s, 9 cm 1.3 s), and turning only the wrist takes about 1 s plus the angle divided by 14 degrees per second (60 degrees took 5.3 s, 160 degrees 12 s), so a wrist turn of about 270 degrees would pass the 20 s wait. The tool ends 2 to 17 mm from the target, furthest when the arm is stretched out past `x` 0.44 m. The driver's handler waits inside the service call (read from its code, not tested), so it answers nothing else until the move ends. `fake_arm` copies the timing, the unreachable-target result and the blocking (`-p time_scale:=0.05` makes it 20 times faster for tests). See "/set_tool behaviour" under Results.
- `/set_gripper` returns as soon as the command is sent (25 ms), while the fingers are still moving at about 0.5 per second. A full close takes about 2 s, and the reading settles after about 3.5 s. `fake_arm` does the same.
- `/get_gripper` is in the same 0 (open) to 1 (closed) units as `/set_gripper`. After commanding 0.0 or 1.0 the fingers rest at 0.006 and 0.997, not exactly 0 and 1 (it read about -0.0008 at power-on). Compare against thresholds, never against exact values.
- `/home` runs the arm's saved "Home" action.
- Only one session can control the arm. Anything else that connects while the driver runs (a second script, the Web App) is read-only and gets `SESSION_NOT_IN_CONTROL` on a move. Stop the driver before using a script that moves the arm.
- From the folded rest pose (joint 3 at 159 degrees, past the range the solver accepts) a Cartesian move is aborted with `INVALID_PARAM`, and `/set_tool` still returns `status: true` with the arm unmoved. The first move away from rest has to be a joint-space move (`/set_joints`) onto an IK solution. Once the arm is pointing down, Cartesian `/set_tool` moves work (see "/set_tool behaviour" under Results).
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

### Where the arm can point down

2026-11-27, read-only: the arm's own inverse kinematics asked for the tool pointing straight down on a 5 cm grid (`docs/reach_pointing_down.csv`, made by `tools/check_wrist_model.py`; nothing moved). Heights are the tool's `z` in the base frame. The table's own height is not known yet (#11), so the grid covers `z` from -0.05 to 0.30 m.

| Tool height `z` | Furthest `x` at any `y` | Furthest `x` with all of `y` -0.15 to 0.15 | Nearest `x` with all of `y` -0.15 to 0.15 |
|---|---|---|---|
| -0.05 | 0.50 | 0.50 | 0.25 |
| +0.00 | 0.50 | 0.50 | 0.20 |
| +0.09 | 0.50 | 0.45 | 0.15 |
| +0.20 | 0.45 | 0.45 | 0.10 |
| +0.30 | 0.40 | 0.40 | 0.15 |

```text
tool height z = 0.00 m   (y from -0.30 to 0.30 m, left to right; # = can point straight down)
  x = 0.55   .............
  x = 0.50   ...#######...
  x = 0.45   .###########.
  x = 0.40   #############
  x = 0.35   #############
  x = 0.30   #############
  x = 0.25   #############
  x = 0.20   #############
  x = 0.15   ######.####.#
  x = 0.10   #.##.....#...

tool height z = 0.20 m   (y from -0.30 to 0.30 m, left to right; # = can point straight down)
  x = 0.55   .............
  x = 0.50   .............
  x = 0.45   ...#######...
  x = 0.40   .###########.
  x = 0.35   #############
  x = 0.30   #############
  x = 0.25   #############
  x = 0.20   #############
  x = 0.15   ############.
  x = 0.10   ############.
```

Reading it: the reach shrinks with height. At table level the arm can point down from about `x` 0.20 out to 0.40 across the whole 0.60 m width, out to 0.45 for `y` within 0.25 m of straight ahead, and out to 0.50 only within 0.15 m; by 30 cm up it stops at `x` 0.40. Very close to the base (`x` 0.15 and under) there are gaps at table level. The holes in the middle of a row (for example `x` 0.25, `y` 0.25 at `z` 0.09) are probably the solver missing a branch rather than the arm being unable to point there, so the map is a safe underestimate.

**Placeholder layout.** The old placeholder board reached `x` 0.60, past what the arm can reach pointing down. `config/calibration.yaml` now has the board at `x` 0.17 to 0.47 and `y` -0.15 to 0.15 (squares 10 cm), and the five tray spots at `y` -0.25, `x` 0.20 to 0.40, which keeps the far squares under `x` 0.45, where moves ended 8 to 17 mm off target. `test_reach.py` checks every square and tray spot, at token height and at the approach height above it, against this map, so a taught layout that is out of reach fails the test with the spot named. The values are still placeholders until `teach` is run with the real board.

### /set_tool behaviour (issue #12)

2026-11-27, empty gripper, nothing on the table, all moves at `z` 0.29 m or higher with a hand on the e-stop. Moves were sent through the driver's own services (`/home`, `/set_tool`), timed from the call to its reply.

**Start and Home.** After power-up the arm sits in its folded rest pose: `x 0.112, y -0.062, z 0.089`, angles 14.0, 175.4, 79.2, joints 356.8, 21.0, 159.7, 275.8, 333.2, 273.3. `/home` took 4.7 s from there and ends at `x 0.439, y 0.194, z 0.448`, angles 90.6, -1.0, 150.0 (the gripper points roughly horizontally), joints 0, 343.9, 75.1, 0, 300.0, 0. To get from Home to pointing down at `(0.40, 0, 0.30)` I used one joint-space move onto the arm's own IK solution (joints 9.7, 325.9, 41.9, 270.0, 255.9, 9.7), checked first with forward kinematics. It took 3.2 s, and the tool stayed above `z` 0.29 m.

**Small moves** from that pose, gripper pointing down, writing "down" both ways:

| Target `x, y, z` | Orientation sent | Reply after | Asked to move | Ended from target |
|---|---|---|---|---|
| 0.45, 0.00, 0.30 | 180, 0, 180 | 0.93 s | 5.0 cm | 8.0 mm |
| 0.45, 0.08, 0.30 | 0, 180, 0 | 1.24 s | 8.0 cm | 12.8 mm |
| 0.40, 0.08, 0.30 | 180, 0, 180 | 0.92 s | 4.0 cm | 16.9 mm |
| 0.40, 0.08, 0.35 | 0, 180, 0 | 0.95 s | 4.7 cm | 2.7 mm |
| 0.40, 0.00, 0.30 | 180, 0, 180 | 1.27 s | 9.3 cm | 2.2 mm |

All five returned `status: true`, kept the tool pointing down (tilt about 0.3 degrees) and stayed where they ended (the next move's starting reading matched). So both `(180, 0, theta_z)` and `(0, 180, theta_z)` work, and Cartesian `/set_tool` works from a pointing-down pose. The three largest misses (8 to 17 mm) all start or end at `x` near 0.44 m, where the elbow is almost straight.

**Wrist-only moves** at `(0.40, 0, 0.30)`, same position and height:

| Wrist yaw change | Sent | Reply after | Result |
|---|---|---|---|
| 30 degrees | `theta_z` 150 | 2.86 s | turned, position within 1.1 mm |
| 60 degrees | `theta_z` -150 (negative) | 5.28 s | accepted, joint 6 went to -20.4 |
| 30 degrees | `theta_z` 180 | 3.06 s | back to joint 6 = 9.7 |
| 158.6 degrees | `theta_z` 0, which the wrist cannot reach | 11.93 s | **no abort**: joint 6 went to its limit of -148.97 and stopped about 21 degrees short, reply `status: true` |
| 158.6 degrees | `theta_z` 180 | 12.40 s | back to joint 6 = 9.7 |

So a negative `theta_z` is fine, and a wrist yaw that cannot be reached gives a silent partial turn instead of a failure. At this spot yaw -21 to 41 degrees cannot be reached.

**Out of reach.** `/set_tool` to `x` = 1.0 m (pointing down, `z` 0.30) returned `status: true` after 0.10 s and the arm did not move.

**Speed.** `/set_tool` runs at about 14 cm/s with a 0.6 s start-up cost, and turns the wrist at about 14 degrees per second. The arm's limits, read from the arm without changing anything: hard 0.30 m/s and 48.7 degrees/s; soft limit for Cartesian trajectories 0.25 m/s with joint speeds 57.3 degrees/s (90 for the wrist); soft limit for joint moves (`/home`, `/set_joints`) 28.6, 28.6, 28.6, 45.8, 45.8, 91.7 degrees/s. The measured speeds are well under the soft limits, so lowering a soft limit would only slow `/set_tool` once it went below them. The Web App can lower them: log in at `http://192.168.1.10` (the arm's default `admin` login), open Menu then Speed Limits, and the Basic tab sets one linear speed (m/s), angular speed, six joint speeds and six joint accelerations for every control mode at once (APPLY, or SET MAX to undo). The Advanced tab sets them per control mode and showed the same values as read above (checked 2026-11-27; nothing was changed). The pages take up to a minute to load, and opening one by typing its URL logs you out, so use the menu. The limits are stored on the arm, which the lab shares, so lower them for a session and put them back with SET MAX afterwards. The driver sets no speed constraint on its actions, so a lower limit slows `/set_tool` only once it is below the 14 cm/s and 14 degrees/s above. For slow motion near the board, set a linear limit of about 0.05 m/s in the Web App before the run. That value is a guess and has not been tried on a real move.

### Gripper

| Measurement | `/get_gripper` | Seconds to settle | Notes |
|---|---|---|---|
| fully open (`0.0`) | 0.006 | 2.4 from fully closed, 0 if already open | 2026-11-25, empty fingers. Rests at 0.005 to 0.006 after the command (3 runs), but read -0.0007 at power-on before any command. |
| fully closed (`1.0`) | 0.997 | 3.1 to 3.4 | 2026-11-25, empty fingers, 3 runs: 0.997, 0.997, 0.996 and 3.12, 3.41, 3.38 s. The reading overshoots to about 1.004 and creeps back to 0.997, which is most of that time. |
| closed on an O | | | |
| closed on an X | | | |

How the fingers move (a separate trace, 0.1 s samples, same day): they run at a constant speed of about 0.5 per second in either direction, so a full close or open reaches 99% of its travel after 2.4 s, half a close takes half as long, and `/set_gripper` itself returns after 25 ms. A close from 0.006 to 0.5 stopped at 0.495, so mid-range commands land within about 0.005 of the request. `fake_arm` copies this.

### Tool orientation and wrist range (issue #10, partly done)

2026-11-25, empty gripper, no board or tokens. Heights are the tool's `z` in the base frame, kept at 0.090 m (the height it rested at) and never lowered. The Kortex forward and inverse kinematics calls were used to plan and check each move before it was sent.

**Pointing straight down.** From rest the tool was tilted 13.9 degrees (`theta_x 13.2, theta_y 175.6`). A joint-space move onto the arm's own IK solution for `(180, 0, theta_z)` took it to 0.1 degrees of tilt at `x 0.111, y -0.062, z 0.090` with joints 2.6, 8.2, 151.0, 270.0, 322.7, 282.7. The arm then reports straight down in either of two equivalent forms, always with `theta_z` in 0 to 180:

| Wrist (joint 6) | Reported `theta_x, theta_y, theta_z` | Same direction as `(180, 0, yaw)` with yaw |
|---|---|---|
| -77.3 | -0.07, -179.99, 79.89 | -100.1 |
| +147.7 | -179.92, 0.14, 34.95 | 34.95 |
| -147.7 | -0.11, 179.83, 150.37 | -29.65 |

So `(180, 0)` and `(0, 180)` are the same "down", the sign of `theta_y` near 180 flips with noise, and the reported `theta_z` can differ by 180 from the one that was commanded. Compare orientations through the rotation, not by subtracting angles. `tool_orientation` in `grasp.yaml` stays at `[180.0, 0.0]`: `/set_tool` was run with both `(180, 0, theta_z)` and `(0, 180, theta_z)` on 2026-11-27 and accepted both, and it accepted a negative `theta_z` as well as 0 to 360 (see "/set_tool behaviour").

**Wrist range at that spot.** Only joint 6 turned and the tool stayed put (`z` 0.0901 to 0.0903 throughout). It reached +147 and -147.7 degrees (the limit is about 149), so with the other joints fixed `joint 6 = 182.6 - yaw`, and yaw 35.6 down to -30.6 (the 66 degrees between them) cannot be reached. Both end moves ended normally and the readings settled within 0.7 degrees of the target. A second, independent check through `/set_tool` at `(0.40, 0, 0.30)` (2026-11-27): asking for a yaw the wrist cannot reach turned joint 6 to its limit of -148.97 degrees and stopped at yaw -21, which is where the scan puts the edge there (the other edge, from `joint 6 = 189.7 - yaw`, is yaw 41).

**Reachable wrist yaw at other spots** (IK only, the arm was not moved there), `z = 0.0903`:

| Spot `x, y` | Yaw that cannot be reached | X angle 45 | 135 | -135 | -45 |
|---|---|---|---|---|---|
| 0.111, -0.062 | -25 to 30 | ok | ok | ok | ok |
| 0.30, 0.00 | -15 to 40 | ok | ok | ok | ok |
| 0.40, -0.12 | -35 to 20 | ok | ok | ok | ok |
| 0.30, 0.25 | 20 to 80 | no | ok | ok | ok |
| 0.45, 0.10 | -5 to 50 | no | ok | ok | ok |

The gap is 55 to 60 degrees wide and moves around with the spot, so the X angles from `grasp.yaml` are not all reachable everywhere. An X looks the same every 90 degrees, so a gap narrower than 90 always leaves a reachable choice. `arm.py` (#3) should try the four angles in order of closeness to the wrist and use the first one the arm accepts, instead of assuming all four work.

**What this means for `arm.py` (#3).** An X angle that falls in the unreachable gap is not refused: the arm turns the wrist as far as it can, stops short and still returns `status: true`. So `arm.py` should pick, from the four X angles, one that is outside the gap at that spot, then check `/get_tool` afterwards. The wrist range (about -149 to +149 degrees) and the gap move with the spot, so this cannot be a fixed list. `unbeatabot.wrist.choose_yaw(x, y, [45, 135, -135, -45])` does this without asking the arm (see "Wrist model" below).

**Not done:** the wrist ends were only physically driven at two spots (`(0.111, -0.062)` at `z` 0.09 and `(0.40, 0)` at `z` 0.30); the other three spots in the table are from IK alone. The table height and the lowest height the tool can point down at are #11.

### Wrist model

2026-11-27. Where the wrist can turn follows from the tool position alone, so `arm.py` can work it out without asking the arm. With the tool pointing straight down at `(x, y)`:

```text
joint 1 = atan2(y, x) + asin(0.067 / hypot(x, y))     (the shoulder sits 6.7 cm to the side of the base axis)
joint 6 = 180 + joint 1 - yaw                         (yaw = theta_z in the (180, 0, theta_z) form /set_tool takes)
reachable when |joint 6| <= 148.98
```

This is `unbeatabot/wrist.py` (`base_angle`, `wrist_angle`, `reachable`, `choose_yaw`). It was found by noticing that `joint 6 + yaw - joint 1` came out as 180 at every spot scanned in the table above, and that joint 1 fitted the offset exactly (0.0670 m, no spread over five spots).

Checked against the arm's own inverse kinematics with `tools/check_wrist_model.py` (read-only, nothing moves): 650 grid spots (`x` 0.10 to 0.55, `y` -0.30 to 0.30 in 5 cm steps, at tool heights -0.05, 0.0, 0.09, 0.20 and 0.30 m), 464 of them able to point down. Joint 1 differed from the model by at most 0.002 degrees, joint 6 at the predicted yaw by at most 0.035 degrees, and all 1856 wrist-edge checks came out as predicted (joint 6 at +-147 reachable, at +-151 not). The unit tests also use the readings from the driven moves (joint 6 of 9.665, 39.65, -20.4 at `(0.40, 0)`; +-147.7 at `(0.111, -0.062)`).

Not covered: the model is for the tool pointing straight down and one arm configuration (the one `/home` and the pointing-down moves above end in), and the 5 cm grid stops short of the closest and furthest spots.

### Picks and places

| Date | Shape | Tray spot | Square | Tries | Pass | Notes |
|---|---|---|---|---|---|---|

### Full games

| Date | Player | Winner | Interventions | Pass | Notes |
|---|---|---|---|---|---|
