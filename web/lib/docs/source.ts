import type * as PageTree from 'fumadocs-core/page-tree';

import type { DocPageMeta } from './types';

export const DOCS_SECTIONS = [
  {
    title: 'Getting Started',
    slugs: ['', 'quick-start'],
  },
  {
    title: 'Robot & Vision',
    slugs: ['hardware', 'markers', 'calibration'],
  },
  {
    title: 'Web App & Support',
    slugs: ['web-bridge', 'troubleshooting'],
  },
] as const;

export const DOCS_META: DocPageMeta[] = [
  {
    slug: [],
    url: '/docs',
    title: 'Introduction',
    description:
      'What Unbeatabot is, how the 3x3 board and unbeatable minimax AI work, and how Demo and Real Robot modes fit together.',
    section: 'Getting Started',
    keywords: ['overview', 'tic-tac-toe', 'minimax', 'kinova', 'gen3 lite', 'ros 2', 'demo', 'board numbering'],
    toc: [
      { title: 'How Unbeatabot Works', url: '#how-it-works', depth: 2 },
      { title: 'Board Numbering & Coordinate Layout', url: '#board-layout', depth: 2 },
      { title: 'Unbeatable Minimax AI', url: '#minimax-ai', depth: 2 },
      { title: 'Demo vs. Real Robot Mode', url: '#demo-vs-real', depth: 2 },
      { title: 'Game States & Input Modes', url: '#game-states', depth: 2 },
      { title: 'Explore the Docs', url: '#explore', depth: 2 },
    ],
    markdown: `# Introduction

Unbeatabot is an unbeatable Tic-Tac-Toe robot built on a Kinova Gen3 Lite 6-DOF arm, ArUco marker vision, ROS 2 Jazzy, and a Next.js web interface.

## How Unbeatabot Works
- Camera watches the 3x3 board using OpenCV ArUco markers (DICT_4X4_50).
- ROS 2 game_manager tracks game state and picks an optimal move using depth-weighted minimax.
- The Kinova Gen3 Lite picks a spare O token beside the board and places it on the chosen square.

## Board Numbering & Coordinate Layout
Squares are numbered row-by-row from 1 to 9:
- Row 1 (nearest the arm): 1, 2, 3
- Row 2 (middle): 4, 5, 6
- Row 3 (nearest the camera): 7, 8, 9
Square 1 is on the -y (O) side; Square 3 is on the +y (X) side.

## Unbeatable Minimax AI
Minimax scores terminal states with (1 if win == me else -1) * (1 + empty_count), preferring quicker wins and slower losses. Human plays X by default (best result is a draw).

## Demo vs. Real Robot Mode
- Demo Mode runs minimax and board simulation purely in the browser without hardware.
- Real Robot Mode connects over HTTP/SSE to web_bridge on http://localhost:8780.`,
  },
  {
    slug: ['quick-start'],
    url: '/docs/quick-start',
    title: 'Quick Start & Launching',
    description:
      'Play immediately in Browser Demo mode, or launch the full Windows + WSL ROS 2 Jazzy stack with game_terminals.ps1 or ros2 launch.',
    section: 'Getting Started',
    keywords: ['quick start', 'demo', 'game_terminals.ps1', 'camera_stream.py', 'ros2 launch', 'wsl', 'jazzy', 'kortex'],
    toc: [
      { title: '1. Browser Demo Mode (No Hardware)', url: '#browser-demo', depth: 2 },
      { title: '2. One-Command Lab Launcher (Windows Terminal)', url: '#windows-terminal', depth: 2 },
      { title: '3. Manual Windows Camera Stream + WSL Launch', url: '#manual-launch', depth: 2 },
      { title: 'ROS 2 Jazzy & Kortex Workspace Setup', url: '#ros2-setup', depth: 2 },
      { title: 'Launch Arguments Reference', url: '#launch-args', depth: 2 },
    ],
    markdown: `# Quick Start & Launching

## 1. Browser Demo Mode (No Hardware)
cd web
pnpm install
pnpm dev
Open http://localhost:3000/play and choose Demo.

## 2. One-Command Lab Launcher (Windows Terminal)
.\\tools\\game_terminals.ps1
.\\tools\\game_terminals.ps1 -Camera 0
.\\tools\\game_terminals.ps1 -StopOnly

Opens 6 tabs: camera, driver, markers, bridge, game, web.

## 3. Manual Windows Camera Stream + WSL Launch
Windows:
python tools/camera_stream.py --camera 1

WSL (Ubuntu 24.04):
export ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1
host=$(ip route show default | awk '{print $3}')
ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:="http://$host:8765/video" web:=true`,
  },
  {
    slug: ['hardware'],
    url: '/docs/hardware',
    title: 'Hardware & Robot Setup',
    description:
      'Kinova Gen3 Lite networking, base frame conventions, e-stop safety rules, gripper grasp parameters, wrist continuity, and LifeCam setup.',
    section: 'Robot & Vision',
    keywords: ['kinova', 'gen3 lite', '192.168.1.10', 'safety', 'e-stop', 'grasp.yaml', 'wrist', 'lifecam', 'table_z'],
    toc: [
      { title: 'Kinova Gen3 Lite & Networking', url: '#kinova-network', depth: 2 },
      { title: 'Base Frame & Workspace Reach', url: '#base-frame', depth: 2 },
      { title: 'Safety Rules & Session Handling', url: '#safety-rules', depth: 2 },
      { title: 'Gripper & Grasp Parameters', url: '#grasp-params', depth: 2 },
      { title: 'Wrist Continuity & Auto-Home Retry', url: '#wrist-continuity', depth: 2 },
      { title: 'Camera Setup (LifeCam Studio)', url: '#camera-setup', depth: 2 },
    ],
    markdown: `# Hardware & Robot Setup

## Kinova Gen3 Lite & Networking
Connect via USB-Ethernet. Arm IP is 192.168.1.10 (Kinova Web App at http://192.168.1.10, default admin/admin).
Use ROS_DOMAIN_ID=87 ROS_LOCALHOST_ONLY=1 on shared lab networks.

## Base Frame & Workspace Reach
+x goes from the arm base across the board toward the camera. +y goes toward X side (square 3); -y goes toward O side (square 1). z points up (calibrated table_z = -0.0018 m). Keep the board sheet clear of x > 0.45 m where IK reach degrades.

## Safety Rules & Session Handling
- Keep a hand on the physical e-stop whenever the arm moves.
- Never command z below calibrated table_z.
- Always /home first from the folded rest pose (joint 3 ~159 deg causes Cartesian INVALID_PARAM).
- Only one Kortex session can control at a time (SESSION_NOT_IN_CONTROL).
- Park in Retract via the Kinova Web App before powering off.`,
  },
  {
    slug: ['markers'],
    url: '/docs/markers',
    title: 'ArUco Markers & Board',
    description:
      'Generate and print DICT_4X4_50 markers at 100% scale, place corner/square/token IDs, and understand covered-square detection and 3D parallax correction.',
    section: 'Robot & Vision',
    keywords: ['aruco', 'DICT_4X4_50', 'make_markers.py', '100 mm', 'markers.yaml', 'parallax', 'spare_pieces', 'covered'],
    toc: [
      { title: 'Generating & Printing Markers', url: '#printing', depth: 2 },
      { title: 'DICT_4X4_50 Marker Assignments', url: '#assignments', depth: 2 },
      { title: 'Physical Board & Spare Pieces Layout', url: '#physical-layout', depth: 2 },
      { title: 'Board Reading & Covered (?) Semantics', url: '#board-reading', depth: 2 },
      { title: '3D Ray Parallax Correction & /spare_pieces', url: '#parallax', depth: 2 },
    ],
    markdown: `# ArUco Markers & Board

## Generating & Printing Markers
python3 tools/make_markers.py markers
Print markers/markers.pdf at 100% (Actual Size, never Fit to Page) on matte paper and verify the 100 mm ruler at the bottom of the page.

## DICT_4X4_50 Marker Assignments
- 0, 1, 2, 3: Board corners (30 mm), just outside squares 1, 3, 9, 7.
- 10 to 18: Square centers (30 mm) for squares 1 to 9.
- 20 to 29: X tokens (15 mm) on the 21 mm center square of the foam plus.
- 30 to 39: O tokens (30 mm) centered on the 70 mm O disc top.

## Board Reading & Covered (?) Semantics
Any 4 board markers locate the grid. When a piece covers a square marker, that square reads as covered (?) until its token is confirmed still.`,
  },
  {
    slug: ['calibration'],
    url: '/docs/calibration',
    title: 'Calibration Guide',
    description:
      'Calibrate camera-to-arm transforms using the interactive browser Recalibrate wizard or the tools/check_markers.py CLI workflow.',
    section: 'Robot & Vision',
    keywords: ['calibration', 'recalibrate', 'start', 'record', 'skip', 'finish', '/get_tool', 'check_markers.py', 'marker_calibration.yaml', 'reach', 'move'],
    toc: [
      { title: 'When & How to Prepare', url: '#preconditions', depth: 2 },
      { title: 'Interactive Browser Recalibrate Wizard', url: '#web-wizard', depth: 2 },
      { title: 'CLI Calibration (Single Host & Split Windows/WSL)', url: '#cli-calibration', depth: 2 },
      { title: 'Fit Checks & Saved YAML Files', url: '#fit-checks', depth: 2 },
      { title: 'Reach & Hover Verification', url: '#verification', depth: 2 },
    ],
    markdown: `# Calibration Guide

## When & How to Prepare
Empty board, 3-4 raised pieces standing beside the board far apart, camera fixed, arm powered on and homed.

## Interactive Browser Recalibrate Wizard
Inside /play -> Calibration -> Recalibrate:
1. Start session (POST /api/calibration/start)
2. Jog the arm to each requested board or piece marker with gamepad or Kinova Web App and click Record (POST /api/calibration/record reads /get_tool)
3. Skip unreachable markers (POST /api/calibration/skip, requires >= 4 board markers and >= 2 piece tops)
4. Finish (POST /api/calibration/finish runs Calibration.fit_points and saves config/marker_calibration.yaml and config/calibration.yaml).

## CLI Calibration
python tools/check_markers.py camera
python tools/check_markers.py calibrate --save-view view.yaml
python3 tools/check_markers.py calibrate --view /mnt/c/.../view.yaml
python3 tools/check_markers.py reach --view /mnt/c/.../view.yaml
python3 tools/check_markers.py move --view /mnt/c/.../view.yaml`,
  },
  {
    slug: ['web-bridge'],
    url: '/docs/web-bridge',
    title: 'Web App & Bridge API',
    description:
      'How the /play 3-step wizard communicates with ros2 run unbeatabot web_bridge over HTTP/SSE, including calibration endpoints and Vercel HTTPS PNA.',
    section: 'Web App & Support',
    keywords: ['web_bridge', '8780', 'sse', '/api/events', '/api/calibration', '/api/player_move', 'cors', 'pna', 'vercel', '/play'],
    toc: [
      { title: 'The /play 3-Step Wizard', url: '#play-wizard', depth: 2 },
      { title: 'Bridge HTTP & SSE Endpoints', url: '#endpoints', depth: 2 },
      { title: 'Interactive Calibration Endpoints', url: '#calibration-endpoints', depth: 2 },
      { title: 'Vercel HTTPS & Private Network Access (PNA)', url: '#cors-pna', depth: 2 },
    ],
    markdown: `# Web App & Bridge API

## The /play 3-Step Wizard
1. Connect: Choose Demo (browser-only) or Real robot (http://localhost:8780 or NEXT_PUBLIC_BRIDGE_URL).
2. Calibration: Inspect saved square size, tableZ, corners, and tray spots, or open Recalibrate.
3. Play: Live board, move status, New Game, and Resume controls.

## Bridge HTTP & SSE Endpoints
- GET /api/events — SSE stream emitting state, status, and calibration
- GET /api/calibration — saved calibration.yaml summary
- POST /api/player_move — {"square": 1..9}
- POST /api/new_game — start a new game
- POST /api/resume — resume from HELP NEEDED states
- POST /api/calibration/{start,record,skip,finish} — interactive gamepad-touch calibration

## Vercel HTTPS & Private Network Access (PNA)
When hosted on Vercel HTTPS, web_bridge permits the deployed Vercel origin in origins and responds to OPTIONS preflight with Access-Control-Allow-Private-Network: true.`,
  },
  {
    slug: ['troubleshooting'],
    url: '/docs/troubleshooting',
    title: 'Troubleshooting',
    description:
      'Fixes for black camera feeds, usbipd V4L2 timeouts, WEAK markers, folded-rest INVALID_PARAM, SESSION_NOT_IN_CONTROL, red faults, and HELP NEEDED states.',
    section: 'Web App & Support',
    keywords: ['troubleshooting', 'black camera', 'usbipd', 'v4l2', 'weak', 'invalid_param', 'session_not_in_control', 'clearfaults', 'help needed', 'symlink'],
    toc: [
      { title: 'Black Camera Feed or Wrong Webcam', url: '#black-camera', depth: 2 },
      { title: 'usbipd V4L2 Timeout in WSL2', url: '#usbipd-timeout', depth: 2 },
      { title: 'WEAK or Missed X Markers', url: '#weak-markers', depth: 2 },
      { title: 'INVALID_PARAM & Folded Rest Pose', url: '#invalid-param', depth: 2 },
      { title: 'SESSION_NOT_IN_CONTROL & Red Faults', url: '#session-faults', depth: 2 },
      { title: 'HELP NEEDED States & Config Reloads', url: '#help-needed', depth: 2 },
    ],
    markdown: `# Troubleshooting

## Black Camera Feed or Wrong Webcam
Use MJPG 1280x720, plug the LifeCam directly into a laptop USB port (not an unpowered hub), and check camera index (0 vs 1).

## usbipd V4L2 Timeout in WSL2
Do not attach the LifeCam via usbipd (causes V4L2 select() timeouts). Run python tools/camera_stream.py --camera 1 on Windows and pass http://<win-host>:8765/video to WSL.

## WEAK or Missed X Markers
Reduce overhead glare, lock focus:=15, verify 100% print scale with the 100 mm ruler, and use matte paper.

## INVALID_PARAM & Folded Rest Pose
From folded rest (joint 3 ~159 deg), Cartesian /set_tool calls silently abort. Always /home first. If sagged near the table, lift via a slow joint move in the Kinova Web App.

## SESSION_NOT_IN_CONTROL & Red Faults
Only one Kortex session can control at a time. Stop kinova_gen3_node before running direct Kortex scripts. Clear red faults with ClearFaults() and verify /get_tool.

## HELP NEEDED States & Config Reloads
Fix the physical piece/board for PICK_HELP, PLACE_HELP, or BOARD_HELP and click Resume in /play (or POST /api/resume). After editing YAML configs, re-run colcon build --symlink-install.`,
  },
];

export const docsPageTree: PageTree.Root = {
  name: 'Unbeatabot Docs',
  children: DOCS_SECTIONS.map((section) => ({
    type: 'folder',
    name: section.title,
    defaultOpen: true,
    children: section.slugs.map((slug) => {
      const url = slug ? `/docs/${slug}` : '/docs';
      const meta = DOCS_META.find((p) => p.url === url)!;
      return {
        type: 'page',
        name: meta.title,
        url: meta.url,
        description: meta.description,
      } satisfies PageTree.Item;
    }),
  })),
};

export function getDocMeta(slug?: string[]): DocPageMeta | undefined {
  const normalized = slug ?? [];
  const target = normalized.length === 0 ? '/docs' : `/docs/${normalized.join('/')}`;
  return DOCS_META.find((p) => p.url === target);
}

export function getDocNeighbours(url: string) {
  const index = DOCS_META.findIndex((p) => p.url === url);
  if (index === -1) return { previous: undefined, next: undefined };
  const prev = index > 0 ? DOCS_META[index - 1] : undefined;
  const next = index < DOCS_META.length - 1 ? DOCS_META[index + 1] : undefined;
  return {
    previous: prev ? { name: prev.title, url: prev.url } : undefined,
    next: next ? { name: next.title, url: next.url } : undefined,
  };
}
