import { Callout } from '@/components/docs/callout';
import { CodeSnippet } from '@/components/docs/codeblock';
import { DocH2, DocStep, DocSteps } from '@/components/docs/prose';
import { Tab, Tabs } from '@/components/docs/tabs';

export function QuickStartDoc() {
  return (
    <>
      <p>
        Choose the workflow that matches what you have in front of you: pure browser simulation, the one-command Windows
        Terminal lab launcher, or manual Windows + WSL ROS 2 launch.
      </p>

      <DocH2 id="browser-demo">1. Browser Demo Mode (No Hardware)</DocH2>
      <p>
        To try the web interface and play against the unbeatable minimax AI locally without ROS 2 or a Kinova arm:
      </p>
      <CodeSnippet
        title="web/"
        code={`cd web
pnpm install
pnpm dev`}
      />
      <p>
        Open <code>http://localhost:3000/play</code> (or the live Vercel deployment), select <strong>Demo</strong>, and
        click any square.
      </p>

      <DocH2 id="windows-terminal">2. One-Command Lab Launcher (Windows Terminal)</DocH2>
      <p>
        On the lab laptop (Windows + WSL Ubuntu 24.04), <code>tools/game_terminals.ps1</code> stops stale processes and
        opens six dedicated Windows Terminal tabs in dependency order:
      </p>
      <CodeSnippet
        title="PowerShell (repo root)"
        code={`# Start all 6 tabs (default LifeCam index 1)
.\\tools\\game_terminals.ps1

# Override camera index if built-in webcam is 1
.\\tools\\game_terminals.ps1 -Camera 0

# Stop all running camera, ROS 2, and web processes
.\\tools\\game_terminals.ps1 -StopOnly`}
      />

      <table>
        <thead>
          <tr>
            <th>Tab</th>
            <th>Host</th>
            <th>Command</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>camera</code></td>
            <td>Windows</td>
            <td><code>python tools/camera_stream.py --camera 1</code> (MJPEG on <code>:8765/video</code>)</td>
          </tr>
          <tr>
            <td><code>driver</code></td>
            <td>WSL</td>
            <td><code>ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10</code></td>
          </tr>
          <tr>
            <td><code>markers</code></td>
            <td>WSL</td>
            <td><code>ros2 run unbeatabot marker_input --ros-args -p camera:=http://$host:8765/video</code></td>
          </tr>
          <tr>
            <td><code>bridge</code></td>
            <td>WSL</td>
            <td><code>ros2 run unbeatabot web_bridge</code> (HTTP/SSE on <code>:8780</code>)</td>
          </tr>
          <tr>
            <td><code>game</code></td>
            <td>WSL</td>
            <td>Prompts for e-stop confirmation, then starts <code>game_manager</code></td>
          </tr>
          <tr>
            <td><code>web</code></td>
            <td>Windows</td>
            <td><code>pnpm dev</code> in <code>web/</code></td>
          </tr>
        </tbody>
      </table>

      <Callout type="warning" title="Hand on the e-stop before pressing Enter">
        The <code>game</code> tab waits for you to press <strong>Enter</strong> before starting{' '}
        <code>game_manager</code> because <code>game_manager</code> immediately homes/parks the arm at startup.
      </Callout>

      <DocH2 id="manual-launch">3. Manual Windows Camera Stream + WSL Launch</DocH2>
      <p>
        If you prefer launching manually instead of using Windows Terminal tabs, serve the USB camera on Windows over
        HTTP so WSL avoids USB/IP (<code>usbipd</code>) frame drops:
      </p>

      <Tabs items={['Real Robot + Web', 'Fake Arm Rehearsal']}>
        <Tab value="Real Robot + Web">
          <DocSteps>
            <DocStep title="Start the camera stream on Windows">
              <CodeSnippet
                title="Windows PowerShell"
                code={`python tools/camera_stream.py --camera 1`}
              />
            </DocStep>
            <DocStep title="Launch ROS 2 stack in WSL">
              <CodeSnippet
                title="WSL Ubuntu 24.04"
                code={`source /opt/ros/jazzy/setup.bash
source ~/unbeatabot/ros2_ws/install/setup.bash
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1

host=$(ip route show default | awk '{print $3}')
ros2 launch unbeatabot unbeatabot.launch.py \\
  fake:=false \\
  input:=markers \\
  camera:="http://$host:8765/video" \\
  web:=true`}
              />
            </DocStep>
          </DocSteps>
        </Tab>
        <Tab value="Fake Arm Rehearsal">
          <CodeSnippet
            title="WSL Ubuntu 24.04 (no hardware)"
            code={`source /opt/ros/jazzy/setup.bash
source ~/unbeatabot/ros2_ws/install/setup.bash
ros2 launch unbeatabot unbeatabot.launch.py view:=true web:=true`}
          />
        </Tab>
      </Tabs>

      <DocH2 id="ros2-setup">ROS 2 Jazzy &amp; Kortex Workspace Setup</DocH2>
      <p>
        On Ubuntu 24.04 / ROS 2 Jazzy (Python 3.12), Kinova&apos;s wheel pins an older protobuf version, so install{' '}
        <code>kortex_api</code> and <code>protobuf==3.20.3</code> into <code>~/kortex</code> and build with{' '}
        <code>colcon</code>:
      </p>
      <CodeSnippet
        title="WSL one-time setup"
        code={`# 1. Kinova Kortex API (Jazzy / Python 3.12)
sudo apt install python3-deprecated
curl -fsSLO https://artifactory.kinovaapps.com:443/artifactory/generic-public/kortex/API/2.6.0/kortex_api-2.6.0.post3-py3-none-any.whl
python3 -m pip install --target ~/kortex --no-deps kortex_api-2.6.0.post3-py3-none-any.whl protobuf==3.20.3
export PYTHONPATH=$HOME/kortex:$PYTHONPATH

# 2. Clone Kinova ROS 2 packages into ros2_ws/src (gitignored)
git clone --depth 1 https://github.com/YorkCFR/kinova /tmp/kinova
cp -r /tmp/kinova/kinova_ws/src/kinova_gen3_interfaces /tmp/kinova/kinova_ws/src/kinova_gen3 ros2_ws/src/

# 3. Install dependencies and build
cd ros2_ws
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash`}
      />

      <DocH2 id="launch-args">Launch Arguments Reference</DocH2>
      <table>
        <thead>
          <tr>
            <th>Argument</th>
            <th>Default</th>
            <th>Description</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>fake</code></td>
            <td><code>true</code></td>
            <td><code>true</code> runs <code>fake_arm</code>; <code>false</code> runs <code>kinova_gen3_node</code></td>
          </tr>
          <tr>
            <td><code>player</code></td>
            <td><code>X</code></td>
            <td>Human shape (<code>X</code> or <code>O</code>); X always moves first</td>
          </tr>
          <tr>
            <td><code>ip</code></td>
            <td><code>192.168.1.10</code></td>
            <td>Kinova Gen3 Lite IP address when <code>fake:=false</code></td>
          </tr>
          <tr>
            <td><code>input</code></td>
            <td><code>keyboard</code></td>
            <td><code>markers</code>, <code>camera</code>, or <code>keyboard</code></td>
          </tr>
          <tr>
            <td><code>camera</code></td>
            <td><code>0</code></td>
            <td>OpenCV camera index or MJPEG URL (e.g., <code>http://&lt;win-host&gt;:8765/video</code>)</td>
          </tr>
          <tr>
            <td><code>view</code></td>
            <td><code>false</code></td>
            <td>Launch OpenCV <code>game_view</code> window</td>
          </tr>
          <tr>
            <td><code>web</code></td>
            <td><code>false</code></td>
            <td>Launch <code>web_bridge</code> HTTP/SSE server on port <code>8780</code></td>
          </tr>
        </tbody>
      </table>
    </>
  );
}
