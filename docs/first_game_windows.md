# First run on Windows + WSL: set up, calibrate, run

Everything on one Ubuntu machine? Use [first_game_ubuntu.md](first_game_ubuntu.md) instead.

Three parts, for the **lab laptop** (Windows + WSL Ubuntu 24.04): **set up**, **calibrate**, **run**.

**Every step that moves the arm:** a hand on the e-stop, the space around it clear, and stop at the
first surprise.

More detail: [calibration_steps.md](calibration_steps.md) (calibration), [markers.md](markers.md)
(how the markers work), `HANDOFF.md` (arm facts and gotchas).

---

## 1. Set up

**Software (once, in WSL)**

1. Get the code.

   **New computer** (no `~/Unbeatabot` yet): download it from GitHub. This also records GitHub as
   `origin`, where later pulls come from:

   ```bash
   cd ~ && git clone --branch main https://github.com/eszain/Unbeatabot.git
   ```

   **Already have it:** get the latest:

   ```bash
   cd ~/Unbeatabot && git fetch origin && git checkout main && git pull origin main
   ```

2. Add the Kinova packages (gitignored; skip if `ros2_ws/src/kinova_gen3` already exists):

   ```bash
   git clone --depth 1 https://github.com/YorkCFR/kinova /tmp/kinova && cp -r /tmp/kinova/kinova_ws/src/kinova_gen3_interfaces /tmp/kinova/kinova_ws/src/kinova_gen3 ros2_ws/src/
   ```

   `kortex_api` 2.6.0.post3 has to be on `PYTHONPATH`, with protobuf 3.20.3. The lab laptop is
   already set up this way.

3. Build:

   ```bash
   cd ~/Unbeatabot/ros2_ws && rosdep install --from-paths src --ignore-src -y && colcon build --symlink-install
   ```

4. In **every WSL terminal** from now on:

   ```bash
   cd ~/Unbeatabot/ros2_ws && source install/setup.bash && export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1 && cd ..
   ```

**The table**

5. Set it up:
   - **Board:** taped flat, within reach. Square 7 is near the edge of what the arm can reach, so
     keep the sheet close to the arm.
   - **Square markers (IDs 10 to 18):** in the middle of each square.
   - **Corner markers (IDs 0 to 3):** just outside each corner. ID 3 goes by square 7, not in it.
   - **Robot pieces (O):** marker on top, centred. Stand **4 or 5 beside the board** on the arm's
     side, within reach and in view.
   - **Player pieces (X):** marker on the middle of the plus, edges along its arms. Keep them off
     the board.
   - **No loose spare markers** anywhere in view.

**The camera**

6. Get the camera into WSL, so the camera and ROS run in one program. In **Windows PowerShell, as
   administrator**:

   ```powershell
   usbipd list
   ```

   Find the LifeCam's bus ID, then:

   ```powershell
   usbipd bind --busid <ID>; usbipd attach --wsl --busid <ID>
   ```

   Back in WSL, check it arrived (`/dev/video0` should be listed; use `--camera 0` below):

   ```bash
   ls /dev/video*
   ```

7. Check the camera reads the markers:

   ```bash
   python3 tools/check_markers.py camera --camera 0
   ```

   Press **q** after a few seconds. All corners (0 to 3), all squares (10 to 18) and the pieces
   should say **OK**. If any say WEAK, fix glare, focus or a curled marker.

**The arm**

8. Connect the arm by USB and power it on. Check it answers:

   ```bash
   ping 192.168.1.10
   ```

   If it sagged when powered off (gripper beside the base, near the table), raise it first with a
   slow, supervised move in the Kinova Web App (http://192.168.1.10).

9. Start the driver in **terminal 1** and leave it running:

   ```bash
   ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
   ```

10. In **terminal 2**, home it. Always home first: from the folded rest pose, moves are silently
    refused.

    ```bash
    python3 tools/arm_cli.py home
    ```

---

## 2. Calibrate

Do this the first time, and again whenever the camera or the board moves.

1. Calibrate (the arm moves only when you jog it):

   ```bash
   python3 tools/check_markers.py calibrate --camera 0
   ```

   1. **Board markers.** Jog the gripper with the Web App or the gamepad, pointing down with the
      fingers closed, until the fingertips touch each named marker's centre. Press **Enter**. The
      far corners are out of reach: press **s** and it offers squares instead. It needs 4; 5 or 6
      is better.
   2. **Piece tops.** Touch the marker on top of 3 or 4 of the pieces standing beside the board,
      far apart.
   3. **Check the printout:**
      - squares about **11.2 cm**,
      - the touches level to within **10 mm**,
      - the camera position roughly where the tripod is,
      - the piece-top errors dropping from centimetres to **a few mm**,
      - no square marker more than **10 mm** off-centre.
   4. When it asks **"Update calibration.yaml?"**, answer **y**. That is what `arm.py` uses to place
      on squares.

2. Reach check (nothing moves):

   ```bash
   python3 tools/check_markers.py reach --camera 0
   ```

   All 9 squares and the pieces beside the board should be **OK**. Move anything that isn't.

3. Hover check (moves the arm):

   ```bash
   python3 tools/check_markers.py move --camera 0
   ```

   Type **yes**. The arm goes home, then hovers 10 cm above each marker. Look from above and answer
   whether it is centred. If it is more than about 5 mm off, calibrate again.

---

## 3. Run

1. **Stop the driver** in terminal 1 (Ctrl-C): the launch file starts its own.

2. Start the game:

   ```bash
   ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=0 view:=true
   ```

3. Play:
   - Start with the board **empty** and the robot's O pieces standing beside it, markers up.
   - **Choose who goes first:** click **You first** or **Robot first** on the screen (or press **1**
     or **2**). It asks again before every game. To skip the question, add `first:=player` or
     `first:=robot` to the launch command.
   - **Just place your X.** The camera reads your move. If it misses one, click the square.
   - The robot picks the O nearest its square, places it, then moves out of the way.
   - **"HELP NEEDED" in red:** do what it says (stand a piece up, or put the token on its square by
     hand), then press **R**.
   - **Game over:** the robot puts the pieces back where they first stood beside the board. Check
     they are all standing, markers up, then press **N** and choose who goes first again.

4. When you are done:
   1. **Ctrl-C** the launch.
   2. Park the arm in its **Retract** pose with the Web App before powering it off.

---

## If something goes wrong

- **A grip misses or a piece lands off-centre:** tune `grasp_height` in `config/grasp.yaml`, or
  calibrate again.
- **An X is picked into its notches:** the fingers should close across the flat ends of the cross.
  Check the X's marker is stuck with its edges along the arms.
- **No `/dev/video0` in WSL:** the WSL kernel has no webcam support. Calibrate in two halves (the
  `--save-view` / `--view` steps in [calibration_steps.md](calibration_steps.md)) and play by
  clicking the squares: leave out `input:=markers camera:=0`. Without the camera the robot takes its
  O pieces from the taught tray spots, so put them there first.
