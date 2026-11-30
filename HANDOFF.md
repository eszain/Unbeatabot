# Handoff: Unbeatabot (Updated 2026-11-30)

For the next agent. Read [README.md](README.md) first, then this file.
**Active repo:** `c:\Extra\code\courses\4421\Unbeatabot` on branch **`main`** (`21c819b`, PR #27).
*(Note: PR #28 — which added `/first_player` buttons and split first-game docs — is backed up at `origin/backup/main-pr28` at `d9c5045`.)*

**Rules from the owner (Zain, `eszain`):**
- No `Co-Authored-By` trailers in commits.
- Keep `graphify-out/`, `.claude/`, `.agents/` in `.gitignore`; run `graphify update .` after code changes/merges.
- Owner PRs may be merged with `gh pr merge --admin` without asking.
- Always confirm before any arm move that is new in kind; always assume a hand on the physical e-stop; never command `z` below the calibrated table height; park in **Retract** via `http://192.168.1.10` before power-off.

---

## Current Status: The Game Works End-to-End

Full live tic-tac-toe games with ArUco markers are **working on the real Kinova Gen3 Lite**:
- **Calibration (`config/calibration.yaml`, `config/marker_calibration.yaml`):** 10 board touches + 10 raised piece-top touches (`11.15 cm` squares, `table_z = -0.0018 m`, camera lens `(0.73, -0.065, 0.312) m`, board residuals `0.9–5.4 mm`, piece-top parallax errors `1.5–12 mm`).
- **Grasp & wrist angles (`config/grasp.yaml`, `unbeatabot/arm.py`):**
  - `grasp_height: 0.002` for both `X` and `O` (`grasp_z = 0.000 m`, gripping `O` cleanly at `~0.82–0.85`).
  - **On-board placement & `O` pickup (`board_angles: [40, 130, -140, -50]`):** 45° diagonal wrist angles so open jaws clear adjacent squares.
  - **Off-board pick & place (`off_board_angles: [85, -95]`):** perpendicular to the board edge (along `y`) so open jaws clear neighboring pieces in the off-board rows.
  - **Minimum-`Δj6` wrist continuity** + automatic `home()` unwind retry if a long cross-board `travel_height` move aborts in Kortex.
- **End-of-game board cleanup (`unbeatabot/marker_input.py`, `unbeatabot/game_manager.py`):**
  - `marker_input` publishes `/board_pieces` alongside `/spare_pieces` and `/board_state`.
  - `game_manager` saves each marker's initial off-board pose and returns `O` pieces first (45° pick → perpendicular place) then `X` pieces (flat-end pick → perpendicular place). Verified returning **8/8 pieces cleanly** on the real arm.
  - *Known minor timing bug to fix:* `_return_pieces()` currently sleeps only `0.4 s` after the final park; if `/board_pieces` is momentarily empty during that frame, cleanup skips. Polling/waiting up to ~2 s for a non-empty `/board_pieces` reading (when the board is non-empty) will fix it.

---

## Next Major Goal: Build the Animate UI Web App

We want to build a web app completely using **[Animate UI](https://github.com/imskyleen/animate-ui)** components where anyone can:
1. Open the web app and connect their laptop to the Kinova arm + webcam (via a lightweight local bridge — e.g. `rosbridge_suite` or a small FastAPI/WebSocket service bridging the existing ROS 2 topics `/game_state`, `/board_state`, `/spare_pieces`, `/board_pieces`, `/player_move`, `/resume`, `/new_game`).
2. Place the board and piece tops in position, then either **run an interactive calibration wizard** or **continue with the saved calibration** (`calibration.yaml` + `marker_calibration.yaml`).
3. Start and play a full game (plus support a `fake_arm` mode when no physical robot is attached).
4. Ideally capture the webcam natively in the browser (`getUserMedia()`) or via the local bridge so Windows/WSL2 users never need `usbipd`.

---

## Lab Runbook: Exact Commands (Windows + WSL Ubuntu 24.04)

### 1. WSL environment & building the workspace
**Important:** `/root/kortex` (`kortex_api 2.6.0.post3` + `protobuf 3.20.3`) and the gitignored Kinova driver (`kinova_gen3`, `kinova_gen3_interfaces`) live under **`root`** in WSL (`wsl -u root`), whereas default `wsl` logs in as `zain`.

```bash
# Enter WSL as root:
wsl -u root

# Sync Windows repo into a fast WSL-native workspace and copy gitignored Kinova packages:
mkdir -p /root/unbeatabot-ws
cp -a /mnt/c/Extra/code/courses/4421/Unbeatabot/. /root/unbeatabot-ws/
rm -rf /root/unbeatabot-ws/.git
cp -a /root/unbeatabot/ros2_ws/src/kinova_gen3 /root/unbeatabot/ros2_ws/src/kinova_gen3_interfaces /root/unbeatabot-ws/ros2_ws/src/

# Build (always rebuild after editing config/*.yaml — colcon symlinks install/ -> build/, not src/):
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="/root/kortex:${PYTHONPATH:-}"
cd /root/unbeatabot-ws/ros2_ws
colcon build --symlink-install
```

In **every WSL terminal** running ROS 2 nodes:
```bash
source /opt/ros/jazzy/setup.bash
source /root/unbeatabot-ws/ros2_ws/install/setup.bash
export PYTHONPATH="/root/kortex:${PYTHONPATH:-}"
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
cd /root/unbeatabot-ws
```

### 2. Camera setup (Windows → WSL MJPEG bridge)
- **Why not `usbipd`?** Although `usbipd-win` attaches the Microsoft LifeCam Studio as `/dev/video0` (`uvcvideo`), WSL2 USB/IP drops UVC frames and hits `V4L2 select() timeout` even in `MJPG` mode.
- **What works cleanly:** Keep the LifeCam on **Windows** (`Camera 0`, verify `cap.get(cv2.CAP_PROP_FOCUS) != -1` so it is not the built-in webcam), and serve it as an HTTP MJPEG stream (`1280×720`, `MJPG`, `AUTOFOCUS=0`, `FOCUS=15`, ~8.3 fps so WSL's 10 Hz `marker_input` never builds buffer lag).
  - Camera settings used across the repo: `MJPG`, `1280×720`, `AUTOFOCUS=0`, `FOCUS=15`. Brightness, contrast, exposure, gain, and white balance are left at hardware defaults.
- **Check Windows host IP from WSL:**
  ```bash
  ip route show default | awk '{print $3}'   # typically 172.19.16.1
  ```
- **Test live markers on Windows directly:**
  ```powershell
  cd C:\Extra\code\courses\4421\Unbeatabot
  python tools/check_markers.py camera --no-window --seconds 5
  ```
- **Two-half calibration (Windows camera + WSL arm):**
  ```powershell
  # Windows:
  python tools/check_markers.py calibrate --save-view C:\Extra\code\courses\4421\Unbeatabot\view.yaml
  ```
  ```bash
  # WSL (with kinova_gen3_node running):
  python3 tools/check_markers.py calibrate --view /mnt/c/Extra/code/courses/4421/Unbeatabot/view.yaml
  python3 tools/check_markers.py reach --view /mnt/c/Extra/code/courses/4421/Unbeatabot/view.yaml
  ```
  *(Note: `check_markers.py calibrate` hardcodes `level=0.01` in `Calibration.fit_points`; if board touch `z` values span > 10 mm, higher board squares can be misclassified as raised pieces.)*

### 3. Robot arm checks, fault clearing & standalone driver
```powershell
# Check USB-Ethernet link:
ping 192.168.1.10
```
```bash
# Standalone driver (ONLY when not using unbeatabot.launch.py, which starts its own):
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10

# Manual CLI checks (in another WSL terminal with same ROS_DOMAIN_ID):
python3 tools/arm_cli.py read
python3 tools/arm_cli.py home
python3 tools/arm_cli.py grip 0.0    # 0 open, 1 closed
KFLOOR=0.10 python3 tools/arm_cli.py tool 0.35 0.00 0.15 180 0 85
```
**Clear a red arm fault from WSL** (stop `kinova_gen3_node` first, and release control in the Kinova Web App `http://192.168.1.10` or Kortex returns `SESSION_NOT_IN_CONTROL`):
```bash
pkill -f kinova_gen3_node || true
PYTHONPATH="/root/kortex:/root/unbeatabot-ws/ros2_ws/src/kinova_gen3/kinova_gen3" python3 -c '
import time
from utilities import DeviceConnection
from kortex_api.autogen.client_stubs.BaseClientRpc import BaseClient
with DeviceConnection("192.168.1.10", 10000, ("admin", "admin")) as r:
    b = BaseClient(r); b.ClearFaults(); time.sleep(1.0); print(b.GetArmState())
'
```

### 4. Launch the live game (or fake-arm rehearsal)
Stop any standalone `kinova_gen3_node` first (`unbeatabot.launch.py` starts its own):
```bash
# Fake arm rehearsal (no hardware):
ros2 launch unbeatabot unbeatabot.launch.py view:=true

# Real arm + full ArUco markers + game screen (via Windows MJPEG stream):
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=http://172.19.16.1:8765/video view:=true

# Real arm + click-to-play (no camera):
ros2 launch unbeatabot unbeatabot.launch.py fake:=false view:=true
```
Game screen keys: click a square to play (click mode), **`R`** to resume after `HELP NEEDED`, **`N`** for a new game, **`Ctrl-C`** to quit.

### 5. Running tests
```bash
# Fast unit tests (~25 s):
cd /root/unbeatabot-ws/ros2_ws/src/unbeatabot
python3 -m pytest -q test/test_arm.py test/test_game_manager.py test/test_marker_input.py test/test_wrist.py

# Full ROS test suite (~3 min due to 30 simulated games in test_full_game.py):
cd /root/unbeatabot-ws/ros2_ws
colcon test --packages-select unbeatabot && colcon test-result --verbose
```

---

## Previous Handoff (Archive — Early 2026-11-30, `feature/lab-bringup`)

> The sections below preserve the earlier lab bring-up notes and hardware facts from before the markers game, calibration, and PR #27 merge were completed.

### Where we were (old)

Working: the arm picked an X and an O and placed them (through `unbeatabot/arm.py`), the camera finds the board and reads X/O, the game manager plays whole games against `fake_arm`, 174 tests pass in ROS (Jazzy, WSL Ubuntu-24.04).

**In progress: re-calibrating the board corners.** The sheet got moved ~4.5 cm away from the arm when its lines were redrawn. Pointed with the fingertip 1 cm above the paper, owner-confirmed:

| corner | arm (x, y) m | note |
|---|---|---|
| `corner_1` (next to square 1: nearest the arm, O side, -y) | (0.233, -0.167) | confirmed |
| `corner_3` (next to square 3: nearest the arm, X side, +y) | (0.223, 0.177) | confirmed |
| `corner_7` | not measured | out of reach; was derived, now stale |

Open problems (old):
1. The two corners are 34.4 cm apart; the sheet is 33.5 cm by ruler. Re-point both and look straight down; one reading may be ~1 cm off.
2. With the sheet there, square 7 (x about 0.51) is at the edge of what the arm can point down at, so `test_reach.py` fails on purpose. Fix by moving the sheet ~4 cm toward the arm and re-taping, then re-point corners 1 and 3, then derive `corner_7` as corner_1 plus 33.5 cm along the board edge perpendicular to the corner_1-corner_3 line.
3. `config/calibration.yaml` has the new corner_1 and corner_3 but a stale `corner_7`. Table z is -0.02 (closed fingertips touch the paper at tool z -0.02). `square_size` is 0.1117.

After the corners: re-teach nothing else; the O tray spots are done (see below). Then fit the marker calibration (markers are not on the table yet) and run a full game.

### Axes and facts (arm base frame, metres) (old)

- +x runs from the base across the board toward the camera; +y toward the X tokens; -y toward the O tokens.
- Tool points straight down with `theta_x theta_y = 180 0`; `theta_z` is the wrist yaw. At yaw 175 the fingers close along x; at -95 or 85 along y.
- Table at tool z -0.02. Grasp/drop at tool z 0.00 (2 cm above the table). Hover to look at corners at -0.01 (1 cm above the paper); never lower. Approach height 0.06-0.08, travel 0.15.
- Gripper: 0.0 open (reads 0.004), 1.0 closed. Closing on a foam token stops at ~0.80-0.90; on nothing it reads 0.997. Above 0.95 is a missed grasp.
- Wrist limit +-149 degrees; use `unbeatabot.wrist` (`choose_yaw`, `wrist_angle`) to pick a reachable yaw. Yaw for joint 6 = 0 is `180 + base_angle(x, y)` wrapped.
- Robot plays O (4 tokens). Tray spots, in order: (0.18,-0.26), (0.26,-0.26), (0.34,-0.26), (0.42,-0.26), z -0.02, tokens 8 cm apart along the board's O edge. Fingers must close across the row (yaw 85 or -95) or opening hits the neighbour. The 5th O is spare.
- The X is a cross; fingers must close across the flat ends of its arms. Closing 45 degrees off (into the notches) closes on nothing.
- Every `/set_tool` ended within 2.5 mm of its target. The driver returns `status: True` even when the arm aborts, so always read the pose back. Several long or low moves stopped short (once 20 cm) while reporting success.

### Driving the arm & gotchas (old)

`tools/arm_cli.py tool` refuses z below `KFLOOR` (default 0.25 m), moves over 0.5 m, and exits with `STOPPED SHORT` if the arm ended more than 5 mm away. Lower `KFLOOR` deliberately per move (0.06 hover, -0.015 corner touching). The driver is gitignored (no licence): `cp -r /tmp/kinova/kinova_ws/src/kinova_gen3 ros2_ws/src/` from `YorkCFR/kinova`; it needs `kortex_api` 2.6.0.post3 (own folder on `PYTHONPATH`, protobuf 3.20.3). It uses `argparse`, so no `--ros-args`.

Gotchas:
- From the folded rest pose a Cartesian move is silently refused: run `home` first. If the arm powered off sagged (gripper beside the base near the table), do a small joint move up first (Kortex `ExecuteAction` REACH_JOINT_ANGLES, check the path with forward kinematics so it never dips). Its saved "Retract" action is the safe idle/shutdown pose; park it there before the owner powers off.
- Only one controller at a time: stop the driver before running a script that talks to Kortex directly (`SESSION_NOT_IN_CONTROL`).
- Far, low points (x above about 0.51 at z 0.06 or lower, or x 0.18 y +0.26 at z 0) are out of reach pointing down. The arm's own IK is the truth: `docs/reach_pointing_down.csv` is a 5 cm grid at z -0.05, 0, 0.06, 0.09, 0.20, 0.30 made by `tools/check_wrist_model.py` (read-only, nothing moves). The grid can miss isolated points; ask the IK with a pointing-down seed before believing a "no".

### Calibrating a corner (old)

1. Estimate the corner in arm coordinates; check reach with the IK.
2. Move to 0.15, then to 0.06 above it, then lower to z -0.01 with the closed fingers (`grip 1.0` first), yaw 175.
3. The owner looks from straight above and says how far the fingertip is from the sheet's corner ("1 cm toward the camera", "toward the X row"). Move by that amount (x toward the camera is +x; toward the X row is +y), repeat until "exactly over it".
4. Record the arm's final (x, y). The camera cannot judge this by itself (parallax: a fingertip 1-2 cm above the paper looks shifted); use the owner's eye, or the camera-and-fit method below.

Camera-and-fit method (what `camcal.py` did, not in the repo): fingertip at four spots at two heights, find it in each frame, follow the vertical down to the table, fit paper to arm with an affine map. It gave a 12-20 mm leftover error because the fingertip detection is not precise; the owner's eye from above was better.

### The camera (old)

- Settings that work: MJPG, 1280x720, autofocus off, focus 15. Raw 1080p or uncompressed video comes out black on this USB. Autofocus hunts on the white sheet and goes blurry.
- Windows device numbers change. Identify the LifeCam as the camera whose `cap.get(cv2.CAP_PROP_FOCUS) != -1` (the laptop's own webcam reports -1). It has been 1, then 0. **Never save a frame without checking which camera it is**: once a frame from the laptop webcam showed a person; it was deleted.
- It stops sending frames after being opened and closed many times. Keep one handle open; unplug and replug into the laptop directly (not a hub) to recover.
- Use the repo code: `unbeatabot.camera_input.open_camera(index, focus=15)`, `tools/snap.py OUT.jpg [camera]` (saves a frame and a copy with squares numbered; its default camera index 1 may now be the laptop webcam, so pass 0), `tools/record_moves.py OUT_DIR [camera] [minutes]`.
- `vision.find_board` finds the white sheet (whiteness = brightness minus 2x saturation, then closing across bold grid lines and opening over tape). Square 1 is the top-left of the camera picture, so the numbering follows the camera. Board found once on the empty board and kept.
- Tokens are black foam. X vs O is by the deepest convexity notch (X about 0.17-0.21, O under 0.05, cutoff 0.10).

### Markers (before placement) (old)

Devyansh's ArUco work is in `docs/markers.md`, `markers.py`, `marker_input`, `tools/check_markers.py`, `tools/make_markers.py`. The owner will place the printed markers later. Before using them:
1. Swap markers ID 3 and ID 16 (3 sits in square 7; 16 is by it).
2. Stick the X markers (20-29) on the X tokens, O markers (30-39) on the O tops; remove loose spares from the camera's view.
3. `config/marker_calibration.yaml` is for the old camera position and board: refit with the camera fixed. `tools/check_markers.py camera` crashes on OpenCV without a GUI and its `Camera` asks for raw 1080p; wrap or fix them.
4. `config/markers.yaml` `square_size` should be 0.1117.

### Team and issues (old)

Open: #2 (hardware bring-up, owner), #11 (table height / real layout), #22-#24 are merged via PRs #25, #26. Sarthak (`25Sarthakv`) game flow, Thao Nhi (`phamnhi1151`) camera, Devyansh (`Devyansh2808`) game view and markers (branch `devyansh/work`).
