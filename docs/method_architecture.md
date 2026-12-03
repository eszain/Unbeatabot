# Method: System Architecture ("How the parts talk")

This document explains **Section 2.1 (Architecture)** of the `/demonstration` page: what each box in the diagram does, what goes **into** each box, and what comes **out** of it.

```text
[Camera] --frames--> [marker_input] --/board_state--> [game_manager] <--/game_state / /player_move--> [web_bridge] <--SSE / POST--> [Browser]
                                                            |
                                                       pick, place
                                                            v
                           [fake_arm] <--same services--> [arm.py] --/set_tool--> [kinova_gen3] --Kortex API--> [Gen3 Lite]
```

---

## End-to-End Turn Flow (At a Glance)

1. **See (`Camera` → `marker_input` → `game_manager`):** The overhead webcam streams frames to `marker_input`, which detects ArUco markers and publishes the settled board state to `game_manager`.
2. **Decide (`game_manager`):** Tracks turns, checks wins/draws, runs minimax to pick the robot's optimal reply, and publishes the full game state to the UI.
3. **Act (`game_manager` → `arm.py` → `kinova_gen3` → `Gen3 Lite`):** `game_manager` calls `arm.py` to pick an `O` piece and place it on the chosen square. `arm.py` sends ROS 2 service calls to `kinova_gen3` (or `fake_arm` during rehearsal), which drives the physical Kinova Gen3 Lite over the Kortex API.
4. **Show & Control (`game_manager` ↔ `web_bridge` ↔ `Browser`):** `web_bridge` streams `/game_state` to the Next.js web app over SSE and forwards browser actions (clicks, new game, resume, calibration) back to ROS 2.

---

## Box-by-Box Breakdown

### 1. `Camera` (`LifeCam, 1280×720`)
- **What it is:** A Microsoft LifeCam Studio mounted on a tripod looking across the board at `1280×720` (MJPG, autofocus off, fixed focus `15`). On Windows + WSL2, `tools/camera_stream.py` captures from the USB camera and serves it as an MJPEG HTTP stream (`http://<host>:8765/video`).
- **What goes in:** Light / physical view of the 3×3 board, corner markers (`0–3`), square markers (`10–18`), and `X`/`O` token markers (`20–24`, `30–34`).
- **What goes out:** **`frames`** → **`marker_input`** (continuous `1280×720` video frames).

---

### 2. `marker_input` (`ArUco to board`)
- **What it is:** ROS 2 perception node (`ros2_ws/src/unbeatabot/unbeatabot/marker_input.py` + `markers.py`). Detects ArUco markers in each frame, applies 3D camera-height parallax correction using `config/marker_calibration.yaml`, and waits until the board holds still before reporting a change.
- **What goes in:**
  - **`frames`** ← **`Camera`** (raw video frames).
  - Saved `config/marker_calibration.yaml` and `config/markers.yaml` at startup.
- **What goes out:**
  - **`/board_state`** → **`game_manager`** (`std_msgs/String`, 9-character string of `'X'`, `'O'`, `'?'`, or `' '` representing squares 1–9).
  - *(Also publishes `/spare_pieces` and `/board_pieces` as JSON lists of `{id, shape, x, y, z, angle}` in the arm's base frame so `game_manager` knows where off-board pieces stand and where to pick pieces up during end-of-game cleanup.)*

---

### 3. `game_manager` (`turn loop, minimax`)
- **What it is:** The central ROS 2 coordinator (`ros2_ws/src/unbeatabot/unbeatabot/game_manager.py` + `game.py`). Owns the official board state, enforces turn order, verifies the camera matches the board (triggering `PICK_HELP`, `PLACE_HELP`, or `BOARD_HELP` if something goes wrong), chooses the robot's move via memoized minimax, and runs end-of-game piece cleanup.
- **What goes in:**
  - **`/board_state`** ← **`marker_input`** (detects the human player's physical move and verifies robot placements; also receives `/spare_pieces` and `/board_pieces`).
  - **`/player_move`** ← **`web_bridge`** (`std_msgs/Int8`, square `1–9` from a browser click, or from `keyboard_input` / `camera_input`; also receives `/new_game` and `/resume` as `std_msgs/Empty`).
- **What goes out:**
  - **`/game_state`** → **`web_bridge`** (latched `std_msgs/String` JSON containing the entire game snapshot: `board`, `player`, `robot`, `state`, `robot_target`, `message`, `result`, `score`).
  - **`pick, place`** → **`arm.py`** (direct Python method calls: `pick` / `pick_at` / `pick_from_board`, `place` / `place_off_board`, `park`).

---

### 4. `web_bridge` (`HTTP and SSE`)
- **What it is:** Lightweight Python HTTP/SSE bridge node (`ros2_ws/src/unbeatabot/unbeatabot/web_bridge.py`, default port `8780`). Translates between ROS 2 topics/services and browser-friendly HTTP endpoints, enforcing CORS origin checks and Private Network Access headers so only the Unbeatabot web app can command the robot.
- **What goes in:**
  - **`/game_state`** ← **`game_manager`** (plus `/board_state` and node/service liveness checks for status, and `config/calibration.yaml` / `/get_tool` for calibration).
  - **`POST`** ← **`Browser`** (HTTP `POST` requests such as `/api/player_move`, `/api/new_game`, `/api/resume`, and `/api/calibration/{start,record,skip,finish}`).
- **What goes out:**
  - **`SSE`** → **`Browser`** (`GET /api/events`, Server-Sent Events stream pushing live `state` and `status` updates, plus `GET /api/calibration`).
  - **`/player_move`** → **`game_manager`** (publishes on `/player_move`, `/new_game`, `/resume`).

---

### 5. `Browser` (`Next.js app`)
- **What it is:** The web frontend in `web/` (Next.js + Animate UI components, hosted at [unbeatabot.eszain.me](https://unbeatabot.eszain.me) or run locally on `localhost:3000`). Renders the landing page (`/`), interactive play interface (`/play` with live board, calibration wizard, scores, sounds, and demo mode), presentation (`/demonstration`), and documentation (`/docs`).
- **What goes in:**
  - **`SSE`** ← **`web_bridge`** (real-time `state`, `status`, and saved `calibration` data).
  - User clicks and keyboard actions (square clicks, New Game, Resume, Calibration controls).
- **What goes out:**
  - **`POST`** → **`web_bridge`** (JSON action requests to play a move, start a new game, resume from help, or step through calibration).

---

### 6. `arm.py` (`pick, place, park`)
- **What it is:** Motion and grasp controller (`ros2_ws/src/unbeatabot/unbeatabot/arm.py`, using `board.py`, `wrist.py`, `config/calibration.yaml`, and `config/grasp.yaml`). Translates high-level board actions into safe vertical trajectories (`travel_height = 15 cm` → `approach_height = 8 cm` → `grasp_z`), chooses reachable wrist yaws (45° diagonal on the board, perpendicular off the board, minimum joint-6 turn), verifies every move arrived within `10 mm`, retries via `home()` on Cartesian aborts, and checks gripper closure (`≤ 0.95`) to detect missed grasps.
- **What goes in:**
  - **`pick, place`** ← **`game_manager`** (high-level method calls with token shape, target square or `(x, y, z, angle)` pose).
  - Pose and gripper feedback ← **`kinova_gen3`** or **`fake_arm`** (`/get_tool`, `/get_gripper`).
- **What goes out:**
  - **`/set_tool`** → **`kinova_gen3`** (ROS 2 service calls: `/set_tool`, `/get_tool`, `/set_gripper`, `/get_gripper`, `/home`).
  - **`same services`** ↔ **`fake_arm`** (exact same ROS 2 service interface when launched with `fake:=true`).

---

### 7. `fake_arm` (`for rehearsal`, dashed box)
- **What it is:** Drop-in software simulator node (`ros2_ws/src/unbeatabot/unbeatabot/fake_arm.py`). Serves the exact same ROS 2 services as the real Kinova driver with realistic timing (or sped up via `time_scale` for automated tests) and configurable grasp failures (`token_stop`).
- **What goes in:**
  - **`same services`** ← **`arm.py`** (`/home`, `/set_tool`, `/get_tool`, `/set_gripper`, `/get_gripper`).
- **What goes out:**
  - **`same services`** → **`arm.py`** (simulated tool pose, gripper position, and reach/abort responses, replacing `kinova_gen3` + `Gen3 Lite` with zero changes to the rest of the stack).

---

### 8. `kinova_gen3` (`Kortex driver`)
- **What it is:** The ROS 2 hardware driver node (`kinova_gen3_node`, wrapping Kinova's `kortex_api` over TCP/UDP to `192.168.1.10`). Bridges ROS 2 service requests into low-level Kinova Kortex Cartesian, Home, and Gripper commands.
- **What goes in:**
  - **`/set_tool`** ← **`arm.py`** (and `/get_tool`, `/set_gripper`, `/get_gripper`, `/home` ROS 2 service requests).
  - Arm telemetry ← **`Gen3 Lite`** (current tool pose, joint angles, gripper position via Kortex API).
- **What goes out:**
  - **`Kortex API`** → **`Gen3 Lite`** (Cartesian action commands, Home action, gripper position commands over USB-Ethernet to `192.168.1.10`).
  - Service replies → **`arm.py`** (completion status, current tool pose, and gripper reading).

---

### 9. `Gen3 Lite` (`the arm`)
- **What it is:** The physical Kinova Gen3 Lite 6-DOF robotic arm with its two-finger foam gripper, connected over USB-Ethernet at `192.168.1.10` with a hardware e-stop always supervised by the operator.
- **What goes in:**
  - **`Kortex API`** ← **`kinova_gen3`** (motion and gripper commands).
- **What goes out:**
  - Physical pick-and-place motion on the paper board and off-board token rows.
  - Real-time tool pose, joint angles, and gripper feedback → **`kinova_gen3`** (over Kortex API).

---

## Connections Summary Table

| From | To | Diagram Label | Interface / Details |
|---|---|---|---|
| `Camera` | `marker_input` | `frames` | `1280×720` MJPG video frames (direct USB or Windows MJPEG stream) |
| `marker_input` | `game_manager` | `/board_state` | ROS 2 topic (`std_msgs/String`, 9-char board; plus `/spare_pieces`, `/board_pieces`) |
| `game_manager` | `web_bridge` | `/game_state` | ROS 2 topic (`std_msgs/String`, latched JSON snapshot of the whole game) |
| `web_bridge` | `game_manager` | `/player_move` | ROS 2 topic (`std_msgs/Int8` square `1–9`; plus `/new_game`, `/resume`) |
| `web_bridge` | `Browser` | `SSE` | HTTP Server-Sent Events (`GET /api/events`, plus `GET /api/calibration`) |
| `Browser` | `web_bridge` | `POST` | HTTP JSON requests (`/api/player_move`, `/api/new_game`, `/api/resume`, `/api/calibration/*`) |
| `game_manager` | `arm.py` | `pick, place` | Python method calls (`pick`, `pick_at`, `pick_from_board`, `place`, `place_off_board`, `park`) |
| `arm.py` | `fake_arm` | `same services` | ROS 2 services (`/home`, `/set_tool`, `/get_tool`, `/set_gripper`, `/get_gripper`) when `fake:=true` |
| `arm.py` | `kinova_gen3` | `/set_tool` | Same 5 ROS 2 services (`kinova_gen3_interfaces`) when `fake:=false` |
| `kinova_gen3` | `Gen3 Lite` | `Kortex API` | Kinova Kortex TCP/UDP commands & telemetry (`192.168.1.10`) |

---

## The Three Key Architectural Notes

1. **One message for the whole game:** `game_manager` publishes the entire game state as a single JSON payload on `/game_state` whenever anything changes (board, active turn, target square, score, status/help message, result). The browser UI and OpenCV `game_view` are pure renderers of that one message.
2. **Inputs can be swapped:** Whether a move arrives from a browser click (`web_bridge`), a terminal (`keyboard_input`), shape vision (`camera_input`), or ArUco markers (`marker_input`), `game_manager` handles it through the same interface—so swapping input modes requires no changes to game logic or arm control.
3. **The fake arm answers the same calls:** `fake_arm` implements the exact same five ROS 2 services as `kinova_gen3` with measured timing, letting the entire stack be rehearsed and tested offline with a single launch flag (`fake:=true`).

---

## Starting a Game & Connecting the Browser

### 1. Does the user run commands in the terminal?
- **Playing against the real robot:** **Yes, once at startup.** A web browser cannot directly open a USB webcam or talk to ROS 2 / Kinova Kortex over USB-Ethernet, so the operator starts the local robot stack from a terminal on the lab laptop:
  - **One-command launcher (Windows + WSL2, recommended):**
    ```powershell
    .\tools\game_terminals.ps1
    ```
    This opens Windows Terminal tabs for all six processes automatically: the Windows MJPEG camera server (`tools/camera_stream.py`), the Kinova driver (`kinova_gen3_node`), ArUco vision (`marker_input`), the HTTP/SSE bridge (`web_bridge`), the game loop (`game_manager`), and optionally the local Next.js dev server.
  - **Manual launch (Linux / WSL2):**
    1. Start `python tools/camera_stream.py --camera 1` on Windows (if using WSL2).
    2. Run `ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:="http://$WIN_HOST:8765/video" web:=true` in WSL2/Linux.
  - After that single launch, the operator does not need to touch the terminal during gameplay.
- **Playing in Demo mode (no hardware):** **No terminal commands at all.** Anyone can open [unbeatabot.eszain.me/play](https://unbeatabot.eszain.me/play), pick **Demo**, and play immediately in the browser.

### 2. How does the robot stack connect to the browser?
- `web_bridge.py` runs an HTTP + Server-Sent Events (SSE) server on the lab laptop at **`http://localhost:8780`**.
- The browser opens **[unbeatabot.eszain.me/play](https://unbeatabot.eszain.me/play)** (hosted over HTTPS) or `http://localhost:3000/play` and connects directly to `http://localhost:8780` on the same machine—nothing goes through a cloud relay.
- **Security & HTTPS-to-localhost handshake:** `web_bridge.py` checks the browser's `Origin` header against an allowlist (`https://unbeatabot.eszain.me`, `http://localhost:3000`, `http://127.0.0.1:3000`) and responds to Chromium's Private Network Access preflight with `Access-Control-Allow-Private-Network: true`, so only the Unbeatabot web app can command the arm.
- **Two channels once connected:**
  - **Robot → Browser (SSE):** The browser opens `GET /api/events`. Whenever `game_manager` publishes a new `/game_state` or node health changes (`arm`, `camera`, `game`), `web_bridge` pushes a live JSON event to the browser.
  - **Browser → Robot (HTTP POST):** Every button press in the UI sends a JSON `POST` to `web_bridge` (`/api/player_move`, `/api/new_game`, `/api/resume`, `/api/calibration/{start,record,skip,finish}`), which translates it into the matching ROS 2 topic publish or service call.

### 3. How do we start and play the game from the browser?
The `/play` page walks through three steps:
1. **Step 1 — Connect:** Choose **Real robot** (pointing to `http://localhost:8780`) or **Demo**, then click **Connect**. The page opens `GET /api/events` and verifies that the bridge, `game_manager`, `arm`, and `camera` are online. Once ready, click **Continue**.
2. **Step 2 — Calibration:** The browser fetches `GET /api/calibration` and displays the board layout. If the camera and board haven't moved, click **Use saved calibration**. If something shifted, click **Recalibrate** to step through touching board/piece markers directly from the browser (`POST /api/calibration/*`).
3. **Step 3 — Play:** The live 3×3 board appears and `game_manager` enters `PLAYER_TURN`.
   - **Your turn (`X`):** Either place a physical `X` foam piece on the real board (`Camera` → `marker_input` → `/board_state` → `game_manager`) **or** click a square in the browser (`POST /api/player_move` → `web_bridge` → `/player_move` → `game_manager`).
   - **Robot's turn (`O`):** `game_manager` computes the optimal minimax square, publishes `/game_state` (the browser highlights the target square), and calls `arm.py` to pick and place an `O` piece on the board.
   - **Recovery & next round:** If the arm pauses for help (`PICK_HELP`, `PLACE_HELP`, `BOARD_HELP`), clicking **Resume** sends `POST /api/resume`. When the game ends (`GAME_OVER`), the arm returns the pieces off-board and clicking **New game** sends `POST /api/new_game` to start the next match.
