# Calibration and marker check: step by step

How to calibrate the camera to the arm with the markers, then check that the markers are read and
the arm can reach them. Written for the lab laptop, where **the camera is on Windows and ROS runs in
WSL**. On a single Ubuntu machine with both, leave out `--save-view` and `--view` and run each step once.

Background and details: [markers.md](markers.md). On one Ubuntu machine, use
[calibration_steps_ubuntu.md](calibration_steps_ubuntu.md) instead.

## 0. Before you start (once)

1. Get the latest main in both copies of the repository (the Windows one and the WSL one):

   ```bash
   git fetch origin && git checkout main && git pull origin main
   ```

   On a new computer, download it first: `git clone --branch main https://github.com/eszain/Unbeatabot.git`

2. On Windows, install what the camera half needs:

   ```powershell
   pip install opencv-python numpy pyyaml
   ```

3. In WSL, build the workspace:

   ```bash
   cd ros2_ws && colcon build --symlink-install && source install/setup.bash
   ```

4. Set up the table:
   - **Square markers** (IDs 10 to 18) in the middle of each square, **corner markers** (IDs 0 to 3)
     near the grid corners. See the guide PDF from `tools/make_markers.py`.
   - **The board is empty:** no pieces on it, and no loose spare markers in view.
   - **3 or 4 pieces stand beside the board**, with their markers on top, in the camera's view and
     far apart (for example two on the arm's side and two on the camera's side). Calibration touches
     their tops to work out the camera's angle, so that markers on top of pieces are read in the
     right place.
   - **The camera is fixed** and sees the whole board, and the pieces beside it, with a margin.
   - **The arm is on.** It has sagged when powered off before, so bring it up with a supervised
     move first.

## 1. Camera check (Windows): are the markers read?

```powershell
python tools/check_markers.py camera
```

- Press **q** after a few seconds. Every corner (0 to 3) and square (10 to 18) should say **OK**.
- If it crashes about windows, add `--no-window --seconds 10`.
- If the picture is black, try another USB port or replug the camera.

## 2. Calibrate, part 1 (Windows): save what the camera sees

```powershell
python tools/check_markers.py calibrate --save-view C:\Users\<you>\view.yaml
```

- It checks that at least 6 square markers are in view, then saves the file.
- **Don't move the camera or the board from here on.**

## 3. Start the arm driver (WSL, terminal 1)

In **every** WSL terminal, first:

```bash
cd ros2_ws && source install/setup.bash && export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
```

Then:

```bash
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
```

## 4. Calibrate, part 2 (WSL, terminal 2): touch the markers

From the repository root:

```bash
python3 tools/check_markers.py calibrate --view /mnt/c/Users/<you>/view.yaml
```

1. **Board markers.** For each marker it names, jog the gripper with the Kinova Web App
   (http://192.168.1.10) or the gamepad, pointing straight down, until the **closed fingertips touch
   the marker's centre**. Then press **Enter**. The far corners are out of the arm's reach: press `s`
   to skip them, and it offers square markers instead. It needs 4; more is better.
2. **Piece tops.** It then names the pieces standing beside the board. Touch the centre of the marker
   on top of each one the same way. At least 2, far apart; 3 or 4 is better. This gives where the
   camera is and how tall the pieces are.
   - If you can't, it asks roughly where the camera lens is (`x y z` in metres from the arm base, a
     tape measure is fine). Without either, markers on top of pieces are read as if they lay on the
     table, which is centimetres off with an angled camera.
3. Read the checks it prints:
   - the square size should be about 11.2 cm,
   - the touched board points should be within 10 mm of each other in height,
   - the camera position should be roughly where the tripod is,
   - for each piece top, the error should drop from centimetres "without the height correction" to
     a few millimetres "with it",
   - no square marker should be more than 10 mm off the middle of its square (re-stick it if so).
4. It saves `ros2_ws/src/unbeatabot/config/marker_calibration.yaml`, replacing the one fitted for
   the old camera position.
5. It asks whether to update `calibration.yaml`. Answer **y** for `arm.py` to use this board. That
   file belongs to issue #2, so tell eszain. Its tray spots are not changed.

## 5. Reach check (WSL): nothing moves

```bash
python3 tools/check_markers.py reach --view /mnt/c/Users/<you>/view.yaml
```

- Every square should say **OK**. The far corners may be out of reach, which was found before and
  is fine.

## 6. Move test (WSL): moves the arm

**Keep a hand on the e-stop.**

```bash
python3 tools/check_markers.py move --view /mnt/c/Users/<you>/view.yaml
```

1. Type **yes**. The arm goes home first.
2. For each marker: **Enter** moves the arm 10 cm above it, **s** skips it, **q** stops.
3. After each move, look from above and answer whether the gripper is centred over the marker:
   **y**, **n**, or how many mm off.
4. At the end it prints a summary and offers to send the arm home.

## 7. Marker tests (any time, no hardware)

The automated tests use made-up camera pictures, so they run anywhere with Python and OpenCV:

```bash
cd ros2_ws/src/unbeatabot && python3 -m pytest test/test_markers.py -v
```

## 8. Play a game with the markers

With the calibration saved, `marker_input` reads the board from the markers and publishes where the
robot's spare pieces are. The robot then picks the spare nearest the square it plays, wherever it
stands beside the board, with the wrist turned to the piece. It doesn't use the tray spots.

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=0 view:=true
```

- **Before the game:** the board is empty and in view, and the robot's pieces (O by default) stand
  beside it, markers up, within the arm's reach.
- **Who goes first:** before every game the screen shows **You first** and **Robot first**. Click
  one (or press **1** or **2**), or launch with `first:=player` or `first:=robot` to skip it.
- **The game screen** (`view:=true`) shows the board, whose turn it is and what to do. Click a square
  to play it, or just place your piece: the camera reads it. **R** carries on after a help message,
  **N** starts the next game.
- **If the robot can't find or grip a piece**, it says so on the screen. Stand one up beside the
  board, marker up, and press **R**.
- **Test first with the fake arm:** leave out `fake:=false`.

`marker_input` needs the camera and ROS in one program. On the lab laptop that means the camera
attached to WSL (for example with `usbipd`), or running the game on a Linux machine with the camera.

## Known limitation

`--save-view` is part of calibration, so it needs the board **empty**. `reach` and `move` with
`--view` cover the squares, corners and the pieces standing beside the board in that view.
