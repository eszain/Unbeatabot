import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2 } from '@/components/docs/prose';

export function WebBridgeDoc() {
  return (
    <>
      <p>
        The Next.js web app in <code>web/</code> talks to ROS 2 through{' '}
        <code>ros2_ws/src/unbeatabot/unbeatabot/web_bridge.py</code>—a standard-library Python{' '}
        <code>ThreadingHTTPServer</code> listening on <code>http://localhost:8780</code> (configurable via{' '}
        <code>NEXT_PUBLIC_BRIDGE_URL</code> and <code>-p port:=8780</code>).
      </p>

      <DocH2 id="play-wizard">The <code>/play</code> 3-Step Wizard</DocH2>
      <ol>
        <li>
          <strong>Connect:</strong> Choose <strong>Demo</strong> (in-browser minimax) or <strong>Real robot</strong>{' '}
          (connects via EventSource to <code>/api/events</code> and displays live game manager, arm, and camera status).
        </li>
        <li>
          <strong>Calibration:</strong> Fetches <code>GET /api/calibration</code>, previews the board footprint (corners
          1, 3, 9, 7) from above, and lets you either accept the saved calibration or open the{' '}
          <strong>Recalibrate</strong> wizard.
        </li>
        <li>
          <strong>Play:</strong> Displays the live 3x3 board, turn/help status banner, move sound effects,{' '}
          <strong>New game</strong> (<code>/api/new_game</code>), and <strong>Resume</strong> (
          <code>/api/resume</code>) controls.
        </li>
      </ol>

      <DocH2 id="endpoints">Bridge HTTP &amp; SSE Endpoints</DocH2>
      <table>
        <thead>
          <tr>
            <th>Method &amp; Path</th>
            <th>Payload / Response</th>
            <th>ROS 2 Action</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>GET /api/events</code></td>
            <td>SSE stream: <code>state</code>, <code>status</code>, <code>calibration</code></td>
            <td>Subscribes to <code>/game_state</code>, node heartbeats, and <code>/board_state</code></td>
          </tr>
          <tr>
            <td><code>GET /api/calibration</code></td>
            <td><code>&#123; squareSize, tableZ, corners, tray, source &#125;</code></td>
            <td>Reads <code>config/calibration.yaml</code></td>
          </tr>
          <tr>
            <td><code>POST /api/player_move</code></td>
            <td><code>&#123; &quot;square&quot;: 1..9 &#125;</code></td>
            <td>Publishes move to <code>/player_move</code></td>
          </tr>
          <tr>
            <td><code>POST /api/new_game</code></td>
            <td>Empty body</td>
            <td>Publishes empty trigger to <code>/new_game</code></td>
          </tr>
          <tr>
            <td><code>POST /api/resume</code></td>
            <td>Empty body</td>
            <td>Publishes empty trigger to <code>/resume</code></td>
          </tr>
        </tbody>
      </table>

      <DocH2 id="calibration-endpoints">Interactive Calibration Endpoints</DocH2>
      <p>
        The interactive browser calibration wizard uses four JSON routes backed by <code>/get_tool</code> and{' '}
        <code>Calibration.fit_points</code>:
      </p>
      <table>
        <thead>
          <tr>
            <th>Endpoint</th>
            <th>Request Body</th>
            <th>Behavior</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>POST /api/calibration/start</code></td>
            <td>Optional <code>&#123; camera, view, markers &#125;</code></td>
            <td>Starts a calibration session and returns ordered board &amp; piece steps</td>
          </tr>
          <tr>
            <td><code>POST /api/calibration/record</code></td>
            <td>Optional <code>&#123; markerId, xyz &#125;</code></td>
            <td>Reads live arm tool position from <code>/get_tool</code> (if <code>xyz</code> omitted) and stores point</td>
          </tr>
          <tr>
            <td><code>POST /api/calibration/skip</code></td>
            <td>Optional <code>&#123; markerId &#125;</code></td>
            <td>Marks the current marker skipped and advances to the next step</td>
          </tr>
          <tr>
            <td><code>POST /api/calibration/finish</code></td>
            <td>Optional <code>&#123; cameraAt, updateTeach &#125;</code></td>
            <td>Runs <code>Calibration.fit_points</code>, saves YAMLs, and broadcasts updated calibration</td>
          </tr>
        </tbody>
      </table>

      <DocH2 id="cors-pna">Vercel HTTPS &amp; Private Network Access (PNA)</DocH2>
      <p>
        <code>web_bridge.py</code> restricts requests via an origin allowlist (<code>DEFAULT_ORIGINS</code>) so arbitrary
        tabs cannot command the robot arm. When the web app is deployed on Vercel over HTTPS and connects to{' '}
        <code>http://localhost:8780</code>, Chromium sends a Private Network Access preflight.
      </p>
      <CodeSnippet
        title="web_bridge.py CORS + PNA headers"
        code={`Access-Control-Allow-Origin: https://<your-app>.vercel.app
Access-Control-Allow-Methods: GET, POST, OPTIONS
Access-Control-Allow-Headers: Content-Type
Access-Control-Allow-Private-Network: true`}
      />
      <Callout type="info" title="Custom origins at launch">
        You can also override allowed origins at runtime via ROS parameters:{' '}
        <code>ros2 run unbeatabot web_bridge --ros-args -p origins:=&quot;[&#39;http://localhost:3000&#39;]&quot;</code>.
      </Callout>
    </>
  );
}
