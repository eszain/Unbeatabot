import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2 } from '@/components/docs/prose';

export function HardwareDoc() {
  return (
    <>
      <p>
        Unbeatabot controls a <strong>Kinova Gen3 Lite</strong> arm paired with an overhead{' '}
        <strong>Microsoft LifeCam Studio</strong>. Understanding the arm&apos;s coordinate frame, reach envelope,
        driver quirks, and grasp parameters prevents collisions and aborted moves.
      </p>

      <DocH2 id="kinova-network">Kinova Gen3 Lite &amp; Networking</DocH2>
      <p>
        Connect the arm to the host via USB-Ethernet. After power-on (~60 seconds), an <code>enx...</code> network
        interface appears and the arm listens at <code>192.168.1.10</code> (Kinova Web App at{' '}
        <code>http://192.168.1.10</code>, default credentials <code>admin</code> / <code>admin</code>).
      </p>
      <CodeSnippet
        title="Verify connectivity & start driver"
        code={`ping 192.168.1.10
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
export PYTHONPATH=$HOME/kortex:$PYTHONPATH
ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10`}
      />
      <Callout type="info" title="Do not pass --ros-args to kinova_gen3_node">
        <code>kinova_gen3_node</code> parses its CLI flags with Python <code>argparse</code> and rejects{' '}
        <code>--ros-args</code>. Pass only <code>--ip 192.168.1.10</code>.
      </Callout>

      <DocH2 id="base-frame">Base Frame &amp; Workspace Reach</DocH2>
      <p>All poses in <code>config/calibration.yaml</code> and <code>/get_tool</code> are in the arm base frame (metres, degrees):</p>
      <ul>
        <li>
          <strong><code>+x</code></strong> extends from the arm base across the board toward the camera.
        </li>
        <li>
          <strong><code>+y</code></strong> points toward the X side (Square 3); <strong><code>-y</code></strong>{' '}
          points toward the O side (Square 1).
        </li>
        <li>
          <strong><code>+z</code></strong> points straight up. Current calibrated <code>table_z</code> is{' '}
          <code>-0.0018 m</code>.
        </li>
      </ul>
      <p>
        Based on the 5 cm IK reachability map (<code>docs/reach_pointing_down.csv</code>), the arm can point straight
        down comfortably between <code>x = 0.20 m</code> and <code>x = 0.45 m</code> across{' '}
        <code>y ∈ [-0.15, 0.15]</code>. Keep the board sheet closer to the arm so Square 7/9 stay clear of{' '}
        <code>x &gt; 0.45 m</code> where IK reach narrows and tool accuracy drops (2–17 mm).
      </p>

      <DocH2 id="safety-rules">Safety Rules &amp; Session Handling</DocH2>
      <Callout type="error" title="Critical Lab Safety Rules">
        <ul>
          <li>Keep a hand on the physical emergency stop whenever the arm is enabled.</li>
          <li>Never command <code>z</code> below the calibrated <code>table_z</code>.</li>
          <li>
            Always run <code>/home</code> first from the folded rest pose (joint 3 ≈ 159° causes Cartesian{' '}
            <code>/set_tool</code> moves to abort with <code>INVALID_PARAM</code>).
          </li>
          <li>
            Only one Kortex session can control the arm at a time (<code>SESSION_NOT_IN_CONTROL</code>). Stop{' '}
            <code>kinova_gen3_node</code> before running direct Kortex scripts or taking control in the Web App.
          </li>
          <li>Park in <strong>Retract</strong> from the Kinova Web App before powering off.</li>
          <li>
            Set <code>ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1</code> in every WSL terminal on shared lab networks.
          </li>
        </ul>
      </Callout>

      <DocH2 id="grasp-params">Gripper &amp; Grasp Parameters</DocH2>
      <p>
        Grasp heights, approach clearances, and finger thresholds live in{' '}
        <code>ros2_ws/src/unbeatabot/config/grasp.yaml</code>:
      </p>
      <table>
        <thead>
          <tr>
            <th>Parameter</th>
            <th>Value</th>
            <th>Meaning</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>approach_height</code></td>
            <td><code>0.08 m</code></td>
            <td>Vertical descent clearance above token or board square</td>
          </tr>
          <tr>
            <td><code>travel_height</code></td>
            <td><code>0.15 m</code></td>
            <td>Carry height between spare tray and board</td>
          </tr>
          <tr>
            <td><code>tool_orientation</code></td>
            <td><code>[180.0, 0.0]</code></td>
            <td><code>theta_x, theta_y</code> pointing gripper straight down</td>
          </tr>
          <tr>
            <td><code>gripper_open</code> / <code>closed</code></td>
            <td><code>0.0</code> / <code>1.0</code></td>
            <td>Open (~0.004 actual) vs closed squeeze command</td>
          </tr>
          <tr>
            <td><code>missed_grasp</code></td>
            <td><code>0.95</code></td>
            <td>Empty close reads ~0.997; X reads ~0.90; O reads ~0.82–0.85</td>
          </tr>
          <tr>
            <td><code>X.grasp_height</code> / <code>O.grasp_height</code></td>
            <td><code>0.002 m</code></td>
            <td>Tool <code>z</code> above table (both verified on real arm)</td>
          </tr>
          <tr>
            <td><code>board_angles</code></td>
            <td><code>[40, 130, -140, -50]</code></td>
            <td>45° diagonal angles on board so open jaws clear neighbor squares</td>
          </tr>
          <tr>
            <td><code>off_board_angles</code></td>
            <td><code>[85, -95]</code></td>
            <td>Perpendicular to board edge so open jaws clear neighboring spare tokens</td>
          </tr>
        </tbody>
      </table>

      <DocH2 id="wrist-continuity">Wrist Continuity &amp; Auto-Home Retry</DocH2>
      <p>
        In <code>unbeatabot/wrist.py</code>, the Kinova Gen3 Lite wrist angle satisfies:
      </p>
      <CodeSnippet
        title="unbeatabot/wrist.py"
        code={`joint_1 = atan2(y, x) + asin(0.067 / hypot(x, y))
joint_6 = 180 + joint_1 - yaw
# Reachable when |joint_6| <= 148.98 deg`}
      />
      <p>
        Among valid candidate yaws (such as <code>X.wrist_angles: [175, -95, -5, 85]</code> or{' '}
        <code>O.wrist_angles: [85, -95]</code>), <code>Arm</code> chooses the yaw with minimum <code>|Δj6|</code> from
        the current wrist angle so joint 6 does not wind past its ±148.98° stop. If a long cross-board move silently
        aborts, <code>Arm</code> automatically calls <code>home()</code> and retries.
      </p>

      <DocH2 id="camera-setup">Camera Setup (LifeCam Studio)</DocH2>
      <p>
        Mount the Microsoft LifeCam Studio on a rigid tripod overlooking the board and spare tokens with a margin on all
        sides. Both <code>tools/camera_stream.py</code> and <code>tools/check_markers.py</code> configure:
      </p>
      <ul>
        <li>
          <strong>Codec &amp; Resolution:</strong> <code>MJPG</code> at <code>1280x720</code> (prevents USB bandwidth
          exhaustion / black frames).
        </li>
        <li>
          <strong>Fixed Focus:</strong> Autofocus disabled (<code>CAP_PROP_AUTOFOCUS = 0</code>),{' '}
          <code>CAP_PROP_FOCUS = 15</code> so hunting on the white board never blurs markers.
        </li>
      </ul>
    </>
  );
}
