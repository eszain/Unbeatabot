import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2 } from '@/components/docs/prose';

export function TroubleshootingDoc() {
  return (
    <>
      <p>
        Common hardware, camera, WSL2, and ROS 2 issues encountered during bring-up and games, along with exact fixes.
      </p>

      <DocH2 id="black-camera">Black Camera Feed or Wrong Webcam</DocH2>
      <ul>
        <li>
          <strong>Uncompressed USB bandwidth limit:</strong> OpenCV defaults to raw frames, which saturate laptop USB
          controllers and return solid black frames. Both <code>camera_stream.py</code> and <code>check_markers.py</code>{' '}
          force <code>MJPG</code> at <code>1280x720</code>.
        </li>
        <li>
          <strong>Power / hub issue:</strong> Plug the LifeCam Studio directly into a laptop USB port rather than an
          unpowered USB hub, or test <code>--width 640 --height 480</code>.
        </li>
        <li>
          <strong>Wrong index (<code>0</code> vs <code>1</code>):</strong> If the laptop&apos;s built-in webcam opens
          instead of the LifeCam, pass <code>--camera 0</code> or <code>-Camera 0</code> to{' '}
          <code>game_terminals.ps1</code>. Checking <code>CAP_PROP_FOCUS != -1</code> distinguishes the LifeCam from
          fixed-focus laptop cameras.
        </li>
      </ul>

      <DocH2 id="usbipd-timeout"><code>usbipd</code> V4L2 Timeout in WSL2</DocH2>
      <Callout type="warning" title="Avoid usbipd for the LifeCam">
        Attaching the LifeCam directly into WSL2 via <code>usbipd</code> frequently drops UVC isochronous packets and
        fails with <code>V4L2 select() timeout</code>.
      </Callout>
      <p>
        Instead, run the lightweight MJPEG streamer on Windows and read the stream URL from WSL:
      </p>
      <CodeSnippet
        title="Windows -> WSL MJPEG stream"
        code={`# Windows
python tools/camera_stream.py --camera 1

# WSL
host=$(ip route show default | awk '{print $3}')
ros2 run unbeatabot marker_input --ros-args -p camera:="http://$host:8765/video"`}
      />

      <DocH2 id="weak-markers"><code>WEAK</code> or Missed X Markers</DocH2>
      <ul>
        <li>
          <strong>Glare &amp; focus:</strong> Reduce overhead specular glare on the tokens and ensure fixed focus is
          locked (<code>focus:=15</code>).
        </li>
        <li>
          <strong>Print scale:</strong> Verify the printed 100 mm ruler on <code>markers.pdf</code> actually measures
          100 mm and that matte paper was used with white quiet-zone borders intact.
        </li>
        <li>
          <strong>Small X marker (15 mm):</strong> If 1280x720 still misses an X marker occasionally, switch to 1080p or
          note that <code>marker_input</code> treats a covered square (<code>?</code>) safely without misreading it as
          empty.
        </li>
      </ul>

      <DocH2 id="invalid-param"><code>INVALID_PARAM</code> &amp; Folded Rest Pose</DocH2>
      <p>
        From the Kinova Gen3 Lite&apos;s folded rest pose, joint 3 sits around <code>159°</code>, outside the Cartesian
        IK solver&apos;s working region. Any Cartesian <code>/set_tool</code> call aborts with <code>INVALID_PARAM</code>{' '}
        while the driver still returns <code>status: true</code>.
      </p>
      <ul>
        <li>
          Always call <code>/home</code> first (<code>python3 tools/arm_cli.py home</code>) before sending Cartesian
          moves.
        </li>
        <li>
          If the arm sagged beside the base when powered off, lift it first using a slow joint-space move in the Kinova
          Web App (<code>http://192.168.1.10</code>).
        </li>
      </ul>

      <DocH2 id="session-faults"><code>SESSION_NOT_IN_CONTROL</code> &amp; Red Faults</DocH2>
      <ul>
        <li>
          <strong>Single control session:</strong> Only one Kortex client can hold motion control at a time. Stop{' '}
          <code>kinova_gen3_node</code> before running direct Kortex scripts or taking control in the Kinova Web App.
        </li>
        <li>
          <strong>Red fault ring on arm:</strong> Stop the driver, clear hardware faults via Kortex{' '}
          <code>ClearFaults()</code> (or the Web App), inspect <code>/get_tool</code>, and re-home before resuming.
        </li>
      </ul>

      <DocH2 id="help-needed"><code>HELP NEEDED</code> States &amp; Config Reloads</DocH2>
      <p>
        If <code>game_manager</code> enters <code>PICK_HELP</code>, <code>PLACE_HELP</code>, or{' '}
        <code>BOARD_HELP</code>:
      </p>
      <ol>
        <li>Read the banner message in <code>/play</code> (or <code>game_view</code>).</li>
        <li>Fix the physical token (e.g., stand an O piece upright or undo an illegal board change).</li>
        <li>
          Click <strong>Resume</strong> in <code>/play</code> (calls <code>POST /api/resume</code>), or press{' '}
          <code>R</code> in <code>game_view</code>.
        </li>
      </ol>
      <Callout type="info" title="Edited YAML files not taking effect?">
        In ROS 2, installed config symlinks point through <code>build/</code>. After editing{' '}
        <code>calibration.yaml</code>, <code>grasp.yaml</code>, or <code>marker_calibration.yaml</code>, re-run{' '}
        <code>colcon build --symlink-install</code> in <code>ros2_ws/</code> and restart the nodes.
      </Callout>
    </>
  );
}
