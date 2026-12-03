<p align="center">
  <a href="https://unbeatabot.eszain.me"><img src="docs/images/unbeatabot-logo.svg" width="320" height="68" alt="Unbeatabot"/></a>
</p>

<p align="center"><b>Website:</b> <a href="https://unbeatabot.eszain.me">unbeatabot.eszain.me</a> &nbsp;&middot;&nbsp; <b>Docs:</b> <a href="https://unbeatabot.eszain.me/docs">unbeatabot.eszain.me/docs</a></p>

<p align="center">
  <a href="https://github.com/eszain/Unbeatabot/actions/workflows/ci.yml"><img src="https://github.com/eszain/Unbeatabot/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"/></a>
  <a href="ros2_ws/src/unbeatabot/package.xml"><img src="https://img.shields.io/badge/License-MIT-blue" alt="License: MIT"/></a>
  <a href="https://unbeatabot.eszain.me/docs"><img src="https://img.shields.io/badge/Docs-unbeatabot.eszain.me%2Fdocs-0b7285?style=flat&logo=readthedocs&logoColor=white" alt="Docs"/></a>
  <a href="https://unbeatabot.eszain.me/play"><img src="https://img.shields.io/badge/Play-unbeatabot.eszain.me%2Fplay-118d4f?style=flat&logoColor=white" alt="Play"/></a>
  <a href="https://docs.ros.org/en/jazzy/"><img src="https://img.shields.io/badge/ROS%202-Jazzy-22314E?style=flat&logo=ros&logoColor=white" alt="ROS 2 Jazzy"/></a>
  <a href="https://www.kinovarobotics.com/product/gen3-lite-robots"><img src="https://img.shields.io/badge/Robot-Kinova%20Gen3%20Lite-18181b?style=flat" alt="Kinova Gen3 Lite"/></a>
  <a href="https://opencv.org/"><img src="https://img.shields.io/badge/Vision-OpenCV%20ArUco-5C3EE8?style=flat&logo=opencv&logoColor=white" alt="OpenCV ArUco"/></a>
  <a href="https://nextjs.org/"><img src="https://img.shields.io/badge/Web-Next.js%2016-000000?style=flat&logo=nextdotjs&logoColor=white" alt="Next.js 16"/></a>
</p>

<p align="center">
  <b>An unbeatable Tic-Tac-Toe robot arm.</b>
  <br/>
  Powered by a Kinova Gen3 Lite, OpenCV ArUco vision, ROS 2 Jazzy, and a live Next.js web app. Place a foam piece on the physical board—or click a square in your browser—and Unbeatabot reads the board, computes the optimal move with minimax, and responds.
</p>

![Unbeatabot landing page](docs/images/home.png)

- **See:** An overhead LifeCam Studio reads ArUco markers on the board and foam pieces, correcting for 3D camera parallax so elevated tokens map accurately to the table.
- **Decide:** Memoized minimax evaluates every line of play (`0` losses across all `642` games) and enforces turn order, board verification, and help recovery states.
- **Act:** Closed-form wrist kinematics and a verified pick-and-place loop drive the Kinova Gen3 Lite—or swap in `fake_arm` for offline rehearsal with one launch flag.

---

## Quick Start

### 1. Play Online (Zero Hardware Required)

Open **[unbeatabot.eszain.me/play](https://unbeatabot.eszain.me/play)**, select **Demo**, and click **Connect**. Demo Mode runs the exact same minimax AI, board state machine, sample lab calibration, interactive calibration walkthrough, and synthesized turn/outcome sounds directly in your browser.

![Unbeatabot play board](docs/images/play.png)

### 2. Run the Web App Locally

```bash
cd web
pnpm install
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) (`/` landing, `/play` 3-step Connect → Calibration → Play wizard, `/docs` documentation).

### 3. Run with the Kinova Gen3 Lite Robot

#### Option A: One-Command Windows + WSL2 Launcher (Recommended)

From PowerShell in the repository root on Windows (opens 6 Windows Terminal tabs: `camera`, `driver`, `markers`, `bridge`, `game`, and `web`):

```powershell
.\tools\game_terminals.ps1              # default LifeCam index 1 (use -Camera 0 if needed)
.\tools\game_terminals.ps1 -StopOnly    # stop all Windows + WSL2 processes cleanly
```

> **Why `camera_stream.py` instead of `usbipd`?** Attaching the LifeCam directly to WSL2 via `usbipd` drops UVC frames (`V4L2 select() timeout`). `tools/camera_stream.py` captures `MJPG 1280×720` (with manual focus `15`) on Windows and serves it to WSL2 at `http://<windows-host>:8765/video`.

#### Option B: Manual Launch (Ubuntu 24.04 / WSL2 + ROS 2 Jazzy)

1. **Install ROS 2 dependencies & build the workspace:**

   ```bash
   cd ros2_ws/src
   git clone --depth 1 https://github.com/YorkCFR/kinova /tmp/kinova
   cp -r /tmp/kinova/kinova_ws/src/kinova_gen3_interfaces .      # required everywhere
   cp -r /tmp/kinova/kinova_ws/src/kinova_gen3 .                 # lab laptop (needs ~/kortex kortex_api + protobuf==3.20.3)
   cd ..
   rosdep install --from-paths src --ignore-src -y
   colcon build --symlink-install
   source install/setup.bash
   ```

   > The Kinova packages are gitignored because the upstream YorkCFR repo carries no license. Plain-Python tests run anywhere via `cd ros2_ws/src/unbeatabot && python -m pytest test`.

2. **Start the camera stream on Windows** (if running ROS in WSL2):

   ```powershell
   python tools/camera_stream.py --camera 1
   ```

3. **Launch the robot, ArUco vision, and HTTP/SSE bridge in WSL2/Linux:**

   ```bash
   export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
   WIN_HOST=$(ip route show default | awk '{print $3}')
   ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:="http://$WIN_HOST:8765/video" web:=true
   ```

   Then open **[unbeatabot.eszain.me/play](https://unbeatabot.eszain.me/play)** (or `http://localhost:3000/play`), choose **Real robot**, and connect to `http://localhost:8780`. `web_bridge` enables CORS for `https://unbeatabot.eszain.me`, `http://localhost:3000`, and `http://127.0.0.1:3000`, and replies with `Access-Control-Allow-Private-Network: true` for HTTPS-to-localhost Private Network Access.

4. **Rehearse without hardware (`fake_arm`):**

   ```bash
   ros2 launch unbeatabot unbeatabot.launch.py view:=true web:=true
   ```

---

## Interactive Calibration

Whenever the camera, tripod, or board shifts, recalibrate without measuring anything by hand:

![Interactive marker calibration dialog](docs/images/calibration.png)

- **In the Browser (`/play` → Calibration → Recalibrate):**
  Steps through detected board corner/square markers and standing piece tops via `POST /api/calibration/{start,record,skip,finish}` on `web_bridge.py`. Jog the gripper with a gamepad or the Kinova Web App to touch ≥ 4 board markers (and optionally 2–4 standing piece tops for camera height/parallax fitting), click **Record `/get_tool`**, and save directly to `config/marker_calibration.yaml` and `config/calibration.yaml`.
- **In the Terminal (`tools/check_markers.py`):**
  - `python tools/check_markers.py camera` — verify ≥ 90% detection on board markers.
  - `python3 tools/check_markers.py calibrate --camera 0` (or `--save-view view.yaml` on Windows + `--view` in WSL) — CLI calibration workflow.
  - `python3 tools/check_markers.py reach` & `move` — check 5 cm IK reachability (`docs/reach_pointing_down.csv`) and hover 10 cm above each marker before playing.

---

## Documentation

Browse the full online documentation at **[unbeatabot.eszain.me/docs](https://unbeatabot.eszain.me/docs)**—covering quick start, hardware setup, ArUco markers, calibration, the HTTP/SSE bridge API, and troubleshooting—or walk through the project overview at **[unbeatabot.eszain.me/demonstration](https://unbeatabot.eszain.me/demonstration)**.

![Unbeatabot documentation site](docs/images/docs.png)

Lab notes and architecture references are also checked into `docs/`: [`docs/first_game.md`](docs/first_game.md), [`docs/calibration_steps.md`](docs/calibration_steps.md), [`docs/markers.md`](docs/markers.md), [`docs/arm_tests.md`](docs/arm_tests.md), and [`docs/method_architecture.md`](docs/method_architecture.md).

---

## Project Details

### Architecture

Unbeatabot cleanly separates browser UI, ROS 2 orchestration, vision, and arm kinematics:

```text
Browser (Next.js at unbeatabot.eszain.me / localhost:3000)
   │  SSE (/api/events) + HTTP POST (/api/player_move, /api/new_game, /api/resume, /api/calibration/*)
   ▼
web_bridge.py (:8780)  ◄──►  ROS 2 Jazzy Topics & Services
                                 ├── marker_input / camera_input / keyboard_input
                                 ├── game_manager (minimax + state machine)
                                 └── arm.py (Kinova Gen3 Lite or fake_arm)
```

- **Web App (`web/`):** Next.js 16 App Router, React 19, Tailwind CSS v4, `@animate-ui/react`, and `fumadocs-ui`.
- **Bridge (`ros2_ws/src/unbeatabot/unbeatabot/web_bridge.py`):** Python standard-library `ThreadingHTTPServer` streaming `/game_state` and node health over SSE and forwarding browser commands and calibration steps to ROS 2.

### Game AI & State Machine

- **Board & AI (`unbeatabot/game.py`):** Squares are numbered row-by-row: `1 2 3` (nearest the arm, `1` on the `-y`/O side, `3` on the `+y`/X side), `4 5 6` (middle), `7 8 9` (nearest the camera). Human plays `X` (moves first by default; `player:=O` also supported). Minimax scores terminal states as `(1 if winner == me else -1) * (1 + empty_count)`, preferring faster wins and slower losses.
- **State Machine (`unbeatabot/game_manager.py`):**

| State | Meaning |
|---|---|
| `SETUP` | Parks the arm and verifies the board starts empty. |
| `PLAYER_TURN` | Waits for a `/player_move` command or a steady physical placement (`camera_steady`, default `1.5s`). |
| `ROBOT_TURN` | Validates board consistency, picks the minimax square, and executes pick-and-place (from `/spare_pieces` if active, otherwise `tray` in `calibration.yaml`). |
| `PICK_HELP` | Pauses and asks for `/resume` if no reachable token is seen or a grasp misses (`missed_grasp: 0.95`). |
| `PLACE_HELP` | Pauses and asks for `/resume` if placement fails or the camera cannot confirm the placed piece. |
| `BOARD_HELP` | Pauses and asks for `/resume` if the camera sees unexpected pieces or missing tokens on the board. |
| `GAME_OVER` | Scores the outcome (`player`, `robot`, `draw`), returns pieces off-board via `/board_pieces` when active, and waits for `/new_game`. |

### ROS 2 Topics & `/game_state` Contract

| Topic | Type | Direction | Description |
|---|---|---|---|
| `/player_move` | `std_msgs/msg/Int8` | Input → `game_manager` | Player move (`1`–`9`). |
| `/board_state` | `std_msgs/msg/String` | Vision → `game_manager` | 9-character board string (`X`, `O`, `' '`, or `?` for covered). |
| `/spare_pieces` | `std_msgs/msg/String` | `marker_input` → `game_manager` | JSON list of off-board `{id, shape, x, y, z, angle}` poses in the arm frame. |
| `/board_pieces` | `std_msgs/msg/String` | `marker_input` → `game_manager` | JSON list of on-board `{id, shape, x, y, z, angle}` poses for end-of-game cleanup. |
| `/new_game` | `std_msgs/msg/Empty` | UI / CLI → `game_manager` | Resets after `GAME_OVER` once the board is clear. |
| `/resume` | `std_msgs/msg/Empty` | UI / CLI → `game_manager` | Resumes from `PICK_HELP`, `PLACE_HELP`, or `BOARD_HELP`. |
| `/game_state` | `std_msgs/msg/String` | `game_manager` → UI / Bridge | Transient-local JSON snapshot published on every state change. |

`/game_state` JSON payload:

```json
{
  "board": "X O  X   ",
  "player": "X",
  "robot": "O",
  "state": "PLAYER_TURN",
  "robot_target": 5,
  "message": "Your turn (X): place your token, then enter its square.",
  "result": null,
  "score": { "player": 0, "robot": 0, "draw": 0 }
}
```

### ArUco Markers (`DICT_4X4_50`)

Generate printable A4 marker sheets (`markers/markers.pdf`) with `python3 tools/make_markers.py markers` (print at **100% / Actual Size** and verify the 100 mm ruler):

| Marker IDs | Assignment | Printed Size | Notes |
|---|---|---|---|
| `0, 1, 2, 3` | Board corners | 30 mm | Placed outside squares `1`, `3`, `9`, `7`. |
| `10`–`18` | Squares `1`–`9` | 30 mm | Centered inside each square; covered (`?`) when occupied. |
| `20`–`29` | `X` tokens | 15 mm | Centered on the 21 mm foam cross hub (`x_height ≈ 0.023 m`). |
| `30`–`39` | `O` tokens | 30 mm | Centered on the 70 mm O disc top (`o_height ≈ 0.0206 m`). |

Because token markers sit ~2–3 cm above the table, an angled tripod camera introduces perspective parallax. `Calibration` fits the 3D camera lens position from touched piece tops and uses 3D ray projection (`to_arm`, `drop`, `to_pixel`) so elevated pieces are located accurately on the table plane.

### Hardware & Safety Rules

- **Robot:** Kinova Gen3 Lite on USB-Ethernet (`192.168.1.10`; Web App at `http://192.168.1.10`).
- **E-stop & Clearances:** Keep a hand on the physical e-stop whenever the real arm is powered. Never command `z` below calibrated `table_z` (`-0.0018 m` in `config/calibration.yaml`).
- **Folded Rest Pose:** Always run `/home` first before sending Cartesian `/set_tool` commands from the folded rest pose (joint 3 near 159° causes `INVALID_PARAM`).
- **Single Controller Session:** Only one Kortex session can control the arm at once (`SESSION_NOT_IN_CONTROL`); release the Kinova Web App before starting `kinova_gen3_node`.
- **Grasp & Wrist Kinematics (`config/grasp.yaml`, `unbeatabot/wrist.py`):** `approach_height: 0.08 m`, `travel_height: 0.15 m`, `grasp_height: 0.002 m` (`X` and `O`), `board_angles: [40, 130, -140, -50]` (diagonal clearance inside grid), `off_board_angles: [85, -95]`. `Arm` chooses the minimum-`Δj6` wrist yaw within `|j6| ≤ 148.98°`.
- **Camera:** Microsoft LifeCam Studio on tripod, `MJPG 1280×720`, autofocus off (`focus: 15`).

### Repository Layout

```text
ros2_ws/src/unbeatabot/          ROS 2 Jazzy package (ament_python)
  unbeatabot/
    game.py                      Board rules and unbeatable minimax AI
    board.py                     Square centers from taught board corners
    arm.py                       Pick, place, park, and cleanup motions (Kinova Gen3 Lite)
    wrist.py                     Continuous wrist yaw & reachability model
    fake_arm.py                  In-memory / fake arm service server for rehearsal
    markers.py                   ArUco DICT_4X4_50 detection, 3D ray calibration & parallax fix
    marker_input.py              ROS node publishing /board_state, /spare_pieces, /board_pieces
    vision.py / camera_input.py  Shape-based OpenCV board reader (no-marker fallback)
    game_manager.py              Turn loop, state machine, /game_state publisher
    web_bridge.py                HTTP/SSE bridge (:8780) + interactive calibration endpoints
    teach.py / game_view.py      CLI teach tool and local OpenCV game viewer
  config/                        calibration.yaml, marker_calibration.yaml, grasp.yaml, markers.yaml
  launch/unbeatabot.launch.py    Unified ROS 2 launch file
  test/                          pytest unit, integration, reachability, and bridge tests
web/                             Next.js 16 + React 19 + Animate UI web app & /docs site
tools/                           game_terminals.ps1, camera_stream.py, check_markers.py, make_markers.py, arm_cli.py
docs/                            Lab notes, calibration guides, reach CSV, and app screenshots (docs/images/)
```

---

## Credits & License

Built for **EECS 4421** (Robotics) at York University.

- **Unbeatabot ROS 2 package & tooling:** MIT License ([`ros2_ws/src/unbeatabot/package.xml`](ros2_ws/src/unbeatabot/package.xml)).
- **Web UI components:** Built with [Animate UI](https://animate-ui.com) (`imskyleen/animate-ui`, `apps/v2`); see [`web/LICENSE-animate-ui.md`](web/LICENSE-animate-ui.md) for license details.
- **Kinova packages (`kinova_gen3`, `kinova_gen3_interfaces`):** Sourced externally from `YorkCFR/kinova` and intentionally excluded from git.
