# Calibration on Ubuntu: step by step

Calibrating the camera to the arm with the markers, on **one Ubuntu machine** with the camera and the
arm plugged into it. On a Windows laptop with ROS in WSL, use [calibration_steps.md](calibration_steps.md)
instead. How it works: [markers.md](markers.md).

Do it the first time, and again whenever the camera or the board moves. Run every command from
`~/Unbeatabot`.

## Before you start

- **The board is empty:** no pieces on it, and no loose spare markers in view.
- **Square markers** (IDs 10 to 18) are in the middle of each square, **corner markers** (IDs 0 to 3)
  just outside the corners.
- **3 or 4 O pieces stand beside the board**, markers on top, in the camera's view, within reach and
  far apart.
- **The camera is fixed** and sees the whole board and the pieces with a margin. Don't touch it
  from here on.
- **The arm is on.** If it sagged when powered off, raise it first with a slow, supervised move in
  the Kinova Web App (http://192.168.1.10).

## 0. Every terminal first

```bash
cd ~/Unbeatabot/ros2_ws && source install/setup.bash && export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1 && cd ..
```

## 1. Find the camera number

```bash
v4l2-ctl --list-devices
```

The LifeCam's `/dev/videoN` gives you `N`. Use it wherever `0` appears below. If `v4l2-ctl` is
missing: `sudo apt install v4l-utils`.

## 2. Camera check (nothing moves)

```bash
python3 tools/check_markers.py camera --camera 0
```

Press **q** after a few seconds. Corners 0 to 3, squares 10 to 18 and the pieces should say **OK**.
If any say WEAK, fix glare, focus or a curled marker. Over SSH with no screen, add
`--no-window --seconds 10`.

## 3. Start the arm driver (terminal 1, leave it running)

```bash
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
```

## 4. Home the arm (terminal 2)

Always home first: from the folded rest pose, moves are silently refused.

```bash
python3 tools/arm_cli.py home
```

## 5. Calibrate (terminal 2)

```bash
python3 tools/check_markers.py calibrate --camera 0
```

1. **Board markers.** For each marker it names, jog the arm with the Web App or the gamepad,
   pointing straight down with the fingers closed, until the **fingertips touch the marker's
   centre**. Then press **Enter**. Press **s** to skip one that is out of reach, and it offers
   another. It needs **4**; 5 or 6 is better.
2. **Piece tops.** Touch the centre of the marker on top of **2 to 4** of the O pieces beside the
   board, far apart, pressing **Enter** each time. This tells it where the camera is, so markers on
   top of pieces are read in the right place. If you can't, it asks roughly where the camera lens is
   (`x y z` in metres from the arm base).
3. **Read the checks it prints:**
   - square size about **11.2 cm**,
   - the touched board points level to within **10 mm**,
   - the camera position roughly where the tripod is,
   - for each piece top, the error dropping from centimetres "without the height correction" to
     **a few mm** "with it",
   - no square marker more than **10 mm** off the middle of its square (re-stick it if so).
4. It saves `ros2_ws/src/unbeatabot/config/marker_calibration.yaml`.
5. **"Update calibration.yaml?"** Answer **y**. That is what `arm.py` uses to place on squares.

## 6. Reach check (nothing moves)

```bash
python3 tools/check_markers.py reach --camera 0
```

All 9 squares and the pieces beside the board should say **OK**. Move anything that isn't.

## 7. Hover check (moves the arm)

**Keep a hand on the e-stop.**

```bash
python3 tools/check_markers.py move --camera 0
```

1. Type **yes**. The arm goes home first.
2. For each marker: **Enter** moves the arm 10 cm above it, **s** skips it, **q** stops.
3. Look from above and answer whether the gripper is centred: **y**, **n**, or how many mm off.
4. More than about 5 mm off? Calibrate again (step 5).

## 8. Play

Stop the driver in terminal 1 (Ctrl-C): the launch file starts its own. Then:

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=0 view:=true
```

The rest is in Part 3 of [first_game_ubuntu.md](first_game_ubuntu.md).
