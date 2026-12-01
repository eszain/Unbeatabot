import {
  Alert02Icon,
  CpuIcon,
  Globe02Icon,
  PlayIcon,
  QrCodeIcon,
  Wrench01Icon,
} from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';

import { Callout } from '@/components/docs/callout';
import { Card, Cards } from '@/components/docs/cards';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2 } from '@/components/docs/prose';

export function IntroductionDoc() {
  return (
    <>
      <p>
        <strong>Unbeatabot</strong> is an unbeatable Tic-Tac-Toe robot powered by a{' '}
        <strong>Kinova Gen3 Lite</strong> 6-DOF arm, OpenCV ArUco marker vision,{' '}
        <strong>ROS 2 Jazzy</strong>, and a Next.js web interface. Place your piece on the physical board (or click a
        square in the browser), and the arm picks up its own token and responds with an optimal move.
      </p>

      <Callout type="info" title="Two ways to run">
        You can play immediately in <strong>Browser Demo</strong> mode with zero robot hardware, or connect to the real
        Kinova Gen3 Lite over the local ROS 2 bridge on <code>http://localhost:8780</code>.
      </Callout>

      <DocH2 id="how-it-works">How Unbeatabot Works</DocH2>
      <p>Each turn follows a closed perception-planning-manipulation loop across three layers:</p>
      <ul>
        <li>
          <strong>Vision (<code>marker_input</code> / <code>camera_input</code>):</strong> A fixed overhead webcam reads
          the 3x3 board using <code>DICT_4X4_50</code> ArUco markers, locates spare off-board tokens on{' '}
          <code>/spare_pieces</code>, and publishes stable board reads to <code>/board_state</code>.
        </li>
        <li>
          <strong>Game Engine (<code>game_manager</code>):</strong> Tracks the game state machine, validates human moves
          on the physical board, evaluates minimax, and sequences arm pick-and-place moves.
        </li>
        <li>
          <strong>Manipulation (<code>arm.py</code> &amp; <code>wrist.py</code>):</strong> Selects the closest reachable
          spare token, computes continuous minimum-<code>Δj6</code> wrist yaws, and executes safe approach, grasp,
          travel, and placement moves.
        </li>
      </ul>

      <DocH2 id="board-layout">Board Numbering &amp; Coordinate Layout</DocH2>
      <p>
        Squares are numbered row-by-row from <code>1</code> to <code>9</code>. Row <code>1 2 3</code> sits nearest
        the Kinova arm base, and row <code>7 8 9</code> sits nearest the camera:
      </p>
      <CodeSnippet
        title="Board orientation (top-down view)"
        code={`            [ Kinova Arm Base ]
     -y (O side)           +y (X side)
        +-----+-----+-----+
        |  1  |  2  |  3  |   <- nearest arm (x ~ 0.18 m)
        +-----+-----+-----+
        |  4  |  5  |  6  |   <- middle row
        +-----+-----+-----+
        |  7  |  8  |  9  |   <- nearest camera (x ~ 0.51 m)
        +-----+-----+-----+
               [ Camera ]`}
      />

      <DocH2 id="minimax-ai">Unbeatable Minimax AI</DocH2>
      <p>
        The minimax planner in <code>unbeatabot/game.py</code> searches all remaining legal moves and scores terminal
        boards with depth weighting:
      </p>
      <CodeSnippet
        title="unbeatabot/game.py"
        code={`score = (1 if win == me else -1) * (1 + empty_count)`}
      />
      <p>
        Because faster wins score higher and slower losses score less negatively, the robot never misses a forced win
        and never allows a fork. By default the human plays <strong>X</strong> (moves first) and the robot plays{' '}
        <strong>O</strong>; the best outcome against Unbeatabot is a draw. Launch with <code>player:=O</code> to play
        as O instead.
      </p>

      <DocH2 id="demo-vs-real">Demo vs. Real Robot Mode</DocH2>
      <p>
        Both modes share the same three-step flow inside <code>/play</code>:
      </p>
      <table>
        <thead>
          <tr>
            <th>Capability</th>
            <th>Browser Demo</th>
            <th>Real Robot (<code>web_bridge</code>)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Hardware &amp; ROS 2 required</td>
            <td>None (runs in browser)</td>
            <td>Kinova Gen3 Lite + webcam + ROS 2</td>
          </tr>
          <tr>
            <td>AI Opponent</td>
            <td>TypeScript minimax (<code>demo-source.ts</code>)</td>
            <td>ROS 2 <code>game_manager</code> + physical arm</td>
          </tr>
          <tr>
            <td>Board Input</td>
            <td>Click squares in browser</td>
            <td>Physical ArUco pieces or click in <code>/play</code></td>
          </tr>
          <tr>
            <td>Calibration</td>
            <td>Sample values + simulated stepping</td>
            <td>Live <code>/get_tool</code> &amp; <code>Calibration.fit_points</code></td>
          </tr>
        </tbody>
      </table>

      <DocH2 id="game-states">Game States &amp; Input Modes</DocH2>
      <p>
        The ROS 2 <code>game_manager</code> moves through seven explicit states published as JSON on{' '}
        <code>/game_state</code>:
      </p>
      <ul>
        <li>
          <code>SETUP</code> — Homes the arm and waits for the board to start empty.
        </li>
        <li>
          <code>PLAYER_TURN</code> — Waits for a valid move from <code>/board_state</code> or <code>/player_move</code>.
        </li>
        <li>
          <code>ROBOT_TURN</code> — Runs minimax, picks a spare token, and places it on the target square.
        </li>
        <li>
          <code>PICK_HELP</code>, <code>PLACE_HELP</code>, <code>BOARD_HELP</code> — Pauses safely when a token grasp
          misses, a placement stalls, or a piece is moved illegally, waiting for human correction + <code>/resume</code>.
        </li>
        <li>
          <code>GAME_OVER</code> — Announces win/draw and waits for <code>/new_game</code> (or cleans up tokens via{' '}
          <code>/board_pieces</code>, returning O tokens first, then X).
        </li>
      </ul>
      <p>
        Select the input source via the launch argument <code>input:=</code>: <code>markers</code> (recommended ArUco
        mode), <code>camera</code> (shape-only OpenCV detector), or <code>keyboard</code> (manual terminal entry).
      </p>

      <DocH2 id="explore">Explore the Docs</DocH2>
      <Cards>
        <Card
          icon={<HugeiconsIcon icon={PlayIcon} strokeWidth={2} />}
          title="Quick Start & Launching"
          description="Run Demo mode in seconds or bring up the 6-tab lab stack."
          href="/docs/quick-start"
        />
        <Card
          icon={<HugeiconsIcon icon={CpuIcon} strokeWidth={2} />}
          title="Hardware & Robot Setup"
          description="Kinova Gen3 Lite safety, base frame, grasp config, and wrist limits."
          href="/docs/hardware"
        />
        <Card
          icon={<HugeiconsIcon icon={QrCodeIcon} strokeWidth={2} />}
          title="ArUco Markers & Board"
          description="Print 100% scale DICT_4X4_50 markers and lay out pieces."
          href="/docs/markers"
        />
        <Card
          icon={<HugeiconsIcon icon={Wrench01Icon} strokeWidth={2} />}
          title="Calibration Guide"
          description="Interactive browser Recalibrate wizard and check_markers.py CLI."
          href="/docs/calibration"
        />
        <Card
          icon={<HugeiconsIcon icon={Globe02Icon} strokeWidth={2} />}
          title="Web App & Bridge API"
          description="HTTP/SSE routes on port 8780, calibration endpoints, and PNA/CORS."
          href="/docs/web-bridge"
        />
        <Card
          icon={<HugeiconsIcon icon={Alert02Icon} strokeWidth={2} />}
          title="Troubleshooting"
          description="Fix black cameras, usbipd timeouts, WEAK markers, and arm faults."
          href="/docs/troubleshooting"
        />
      </Cards>
    </>
  );
}
