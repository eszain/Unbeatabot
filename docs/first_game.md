# Running everything and playing the first game

From a fresh start to a full game on the real arm, for the **lab laptop** (Windows + WSL Ubuntu
24.04). It goes from safest to riskiest: the fake arm first, then the real arm with clicks, then the
camera and markers.

**Every step that moves the arm:** a hand on the e-stop, the space around it clear, and stop at the
first surprise.

More detail: [calibration_steps.md](calibration_steps.md) (calibration), [markers.md](markers.md)
(how the markers work), `HANDOFF.md` (arm facts and gotchas).

---

## Part A: Software setup (once, in WSL)

1. Get the latest code:

   ```bash
   cd ~/Unbeatabot && git fetch origin && git checkout devyansh/work && git pull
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

4. Run the tests, including the ones that need ROS:

   ```bash
   colcon test --packages-select unbeatabot && colcon test-result --verbose
   ```

   All should pass. If one fails, stop and fix it first.

5. In **every WSL terminal** from now on:

   ```bash
   cd ~/Unbeatabot/ros2_ws && source install/setup.bash && export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1 && cd ..
   ```

---

## Part B: Rehearse with the fake arm (no hardware)

6. Play a whole game against the fake arm, with the game screen:

   ```bash
   ros2 launch unbeatabot unbeatabot.launch.py view:=true
   ```

   - **Choose who goes first:** click **You first** or **Robot first** (or press **1** or **2**).
   - **Click a square** to play it.
   - **N** starts a new game once one ends.
   - **Ctrl-C** quits.

   If this works, the software side is fine.

---

## Part C: Bring up the real arm

7. Connect the arm by USB and power it on. Check it answers:

   ```bash
   ping 192.168.1.10
   ```

   If it sagged when powered off (gripper beside the base, near the table), raise it first with a
   slow, supervised move in the Kinova Web App (http://192.168.1.10).

8. Start the driver in **terminal 1** and leave it running:

   ```bash
   ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
   ```

9. In **terminal 2**, check you can read the arm, then home it. Always home first: from the folded
   rest pose, moves are silently refused.

   ```bash
   python3 tools/arm_cli.py read
   ```

   ```bash
   python3 tools/arm_cli.py home
   ```

---

## Part D: Board, markers and camera

10. Set up the table:
    - **Board:** taped flat, within reach. Square 7 is near the edge of what the arm can reach, so
      keep the sheet about 4 cm closer to the arm than last time.
    - **Square markers (IDs 10 to 18):** in the middle of each square.
    - **Corner markers (IDs 0 to 3):** just outside each corner. ID 3 goes by square 7, not in it.
    - **Robot pieces (O):** marker on top, centred. Stand **4 or 5 beside the board** on the arm's
      side, within reach and in view.
    - **Player pieces (X):** marker on the middle of the plus, edges along its arms. Keep them off
      the board.
    - **No loose spare markers** anywhere in view.

11. Get the camera into WSL, so the camera and ROS run in one program. In **Windows PowerShell, as
    administrator**:

    ```powershell
    usbipd list
    ```

    Find the LifeCam's bus ID, then:

    ```powershell
    usbipd bind --busid <ID>; usbipd attach --wsl --busid <ID>
    ```

    Back in WSL, check it arrived:

    ```bash
    ls /dev/video*
    ```

    - **`/dev/video0` appears:** use `--camera 0` everywhere below.
    - **Nothing appears:** the WSL kernel has no webcam support. Calibrate in two halves instead
      (the `--save-view` / `--view` steps in [calibration_steps.md](calibration_steps.md)), and play
      the game by clicking (Part G, option 1) instead of with markers.

12. Camera check:

    ```bash
    python3 tools/check_markers.py camera --camera 0
    ```

    Press **q** after a few seconds. All corners (0 to 3), all squares (10 to 18) and the pieces
    should say **OK**. If any say WEAK, fix glare, focus or a curled marker.

---

## Part E: Calibrate (the arm moves, slowly, under your control)

13. Calibrate:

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

14. Reach check (nothing moves):

    ```bash
    python3 tools/check_markers.py reach --camera 0
    ```

    All 9 squares and the pieces beside the board should be **OK**. Move anything that isn't.

15. Hover test (moves the arm):

    ```bash
    python3 tools/check_markers.py move --camera 0
    ```

    Type **yes**. The arm goes home, then hovers 10 cm above each marker. Look from above and answer
    whether it is centred. If it is more than about 5 mm off, redo step 13.

---

## Part F: One pick and place by hand

16. The last check before a game. In terminal 2:

    ```bash
    python3
    ```

    ```python
    import rclpy; rclpy.init()
    from unbeatabot.arm import Arm
    arm = Arm(); arm.park()
    arm.pick_at('O', x, y, -0.02, 0.0)   # x, y: one O from the reach printout
    arm.place('O', 5); arm.park()
    ```

    - **The O lands in the middle of square 5:** go on.
    - **It lands off-centre:** redo the calibration (step 13).
    - **The grip misses:** tune `grasp_height` in `config/grasp.yaml`. The O value is still a guess.

---

## Part G: The first game

**Stop the driver from step 8 first** (Ctrl-C): the launch file starts its own.

**Option 1: click to play (no camera needed).** The robot takes its pieces from the taught tray
spots, so put 4 O pieces on them first.

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false view:=true
```

Choose who goes first on the screen. You are X: on your turn, put your X on the board, then
click its square.

**Option 2: the full markers game (the real goal).**

```bash
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=0 view:=true
```

- Start with the board **empty** and the robot's O pieces standing beside it, markers up.
- **Choose who goes first:** click **You first** or **Robot first** on the screen (or press **1** or
  **2**). It asks again before every game. To skip the question, add `first:=player` or
  `first:=robot` to the launch command.
- **Just place your X.** The camera reads your move; there is nothing to click.
- The robot picks the O nearest its square, places it, then moves out of the way.

**During the game:**

- **"HELP NEEDED" in red:** do what it says (stand a piece up, or put the token on its square by
  hand), then press **R**.
- **Game over:** the robot puts the pieces back where they first stood beside the board. Check
  they are all standing, markers up, then press **N** and choose who goes first in the next game.

**Ending the session:**

1. **Ctrl-C** the launch.
2. Park the arm in its **Retract** pose with the Web App before powering it off.
3. Write down what happened in `progress.md`, then commit and push.

---

## What to expect the first time

- The O's grasp height may need tuning (step 16).
- The first time the robot picks an X, watch that the fingers close across the flat ends of the
  cross, not into the notches.
- Whatever goes wrong, write it down. Those notes are the next fixes.
