import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2, DocStep, DocSteps } from '@/components/docs/prose';
import { Tab, Tabs } from '@/components/docs/tabs';

export function CalibrationDoc() {
  return (
    <>
      <p>
        Calibration maps camera pixels into the Kinova arm&apos;s base frame and solves the 3D camera lens position for
        raised token parallax correction. You only need to recalibrate when the camera, arm base, or board markers
        move.
      </p>

      <DocH2 id="preconditions">When &amp; How to Prepare</DocH2>
      <ul>
        <li>
          <strong>Empty board:</strong> Remove all X and O pieces from the 3x3 grid and hide any loose spare markers.
        </li>
        <li>
          <strong>Stand 3–4 pieces beside the board:</strong> Place raised X and O tokens far apart (e.g., two on the
          arm side, two on the camera side) inside the camera&apos;s view.
        </li>
        <li>
          <strong>Arm powered &amp; homed:</strong> Verify <code>ping 192.168.1.10</code>, start{' '}
          <code>kinova_gen3_node</code>, and keep a hand on the e-stop.
        </li>
        <li>
          <strong>Camera fixed:</strong> Do not bump the tripod or board sheet once calibration begins.
        </li>
      </ul>

      <DocH2 id="web-wizard">Interactive Browser Recalibrate Wizard</DocH2>
      <p>
        When connected to the real robot bridge (<code>web_bridge</code>) in <code>/play</code>, Step 2 (
        <strong>Calibration</strong>) displays the currently saved square size, <code>tableZ</code>, corners, and tray
        count. Click <strong>Recalibrate</strong> to step through every board and piece marker directly in the browser:
      </p>
      <DocSteps>
        <DocStep title="Start session (POST /api/calibration/start)">
          <p>
            Initializes a calibration session from the current camera view (<code>marker_input</code> / saved view) and
            returns ordered <code>steps</code>: board markers (corners + squares) followed by spare piece-top markers.
          </p>
        </DocStep>
        <DocStep title="Touch & Record each marker (POST /api/calibration/record)">
          <p>
            Jog the gripper pointing straight down with the gamepad or Kinova Web App until the closed fingertips touch
            the center of the highlighted marker, then click <strong>Record</strong>. The bridge calls{' '}
            <code>/get_tool</code> and records the arm&apos;s <code>[x, y, z]</code> coordinates.
          </p>
        </DocStep>
        <DocStep title="Skip unreachable markers (POST /api/calibration/skip)">
          <p>
            Far corners may lie outside the arm&apos;s pointing-down envelope. Click <strong>Skip</strong> to advance
            to the next marker. At least <strong>4 board markers</strong> (and ideally <strong>2+ piece tops</strong>)
            are required before finishing.
          </p>
        </DocStep>
        <DocStep title="Finish & Fit (POST /api/calibration/finish)">
          <p>
            Runs <code>Calibration.fit_points(..., level=0.01)</code>, updates{' '}
            <code>config/marker_calibration.yaml</code> and <code>config/calibration.yaml</code>, and returns fit
            diagnostics (square size, table <code>z</code> spread, worst board marker error, and solved camera
            position).
          </p>
        </DocStep>
      </DocSteps>

      <Callout type="info" title="Keep board touches level within 10 mm">
        <code>Calibration.fit_points(..., level=0.01)</code> uses a 10 mm height tolerance to separate flat board
        touches from raised piece tops. Keep fingertips consistently at table height for board markers.
      </Callout>

      <DocH2 id="cli-calibration">CLI Calibration (Single Host &amp; Split Windows/WSL)</DocH2>
      <p>
        You can also run calibration from the terminal with <code>tools/check_markers.py</code>. First check that
        every corner (<code>0–3</code>) and square (<code>10–18</code>) reads at <code>≥ 90%</code>:
      </p>
      <CodeSnippet
        title="Check camera marker visibility"
        code={`python tools/check_markers.py camera`}
      />

      <Tabs items={['Split Windows + WSL', 'Single Linux Host']}>
        <Tab value="Split Windows + WSL">
          <DocSteps>
            <DocStep title="1. Save camera view on Windows">
              <CodeSnippet
                title="Windows PowerShell"
                code={`python tools/check_markers.py calibrate --save-view C:\\Users\\<you>\\view.yaml`}
              />
            </DocStep>
            <DocStep title="2. Touch markers in WSL">
              <CodeSnippet
                title="WSL Ubuntu 24.04 (with kinova_gen3_node running)"
                code={`export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
python3 tools/check_markers.py calibrate --view /mnt/c/Users/<you>/view.yaml`}
              />
            </DocStep>
          </DocSteps>
        </Tab>
        <Tab value="Single Linux Host">
          <CodeSnippet
            title="Ubuntu / WSL with direct camera"
            code={`python3 tools/check_markers.py calibrate --camera 0`}
          />
        </Tab>
      </Tabs>

      <DocH2 id="fit-checks">Fit Checks &amp; Saved YAML Files</DocH2>
      <p>Inspect the calibration report before accepting changes:</p>
      <ul>
        <li>
          <strong>Square size:</strong> Should match your printed grid (~<code>11.15 cm</code>).
        </li>
        <li>
          <strong>Table height spread:</strong> Touched board points should stay within <code>10 mm</code> in{' '}
          <code>z</code>.
        </li>
        <li>
          <strong>Square center offset:</strong> No square marker should be more than <code>10 mm</code> off the center
          of its grid square (re-stick if higher).
        </li>
        <li>
          <strong>Camera position &amp; parallax drop:</strong> Piece-top error should fall from several centimetres
          without height correction to a few millimetres with it.
        </li>
      </ul>
      <p>
        Both <code>config/marker_calibration.yaml</code> (homography planes, <code>camera</code> position, learned{' '}
        <code>board</code>, <code>x_height</code>, <code>o_height</code>) and <code>config/calibration.yaml</code>{' '}
        (<code>square_size</code> and corners <code>1, 3, 7, 9</code>) are updated. Re-run{' '}
        <code>colcon build --symlink-install</code> in <code>ros2_ws/</code> if nodes read from installed config.
      </p>

      <DocH2 id="verification">Reach &amp; Hover Verification</DocH2>
      <p>Verify reachability read-only first, then hover 10 cm above each marker with a hand on the e-stop:</p>
      <CodeSnippet
        title="Verify reach (no motion) and move (hover 10 cm)"
        code={`# 1. Read-only IK reachability check against docs/reach_pointing_down.csv
python3 tools/check_markers.py reach --view /mnt/c/Users/<you>/view.yaml

# 2. Hover 0.10 m above each marker, prompting before each move (MOVES THE ARM)
python3 tools/check_markers.py move --view /mnt/c/Users/<you>/view.yaml --hover 0.10`}
      />
    </>
  );
}
