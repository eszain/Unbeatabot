/**
 * The arm's geometry as used by the project. Same equations as
 * ros2_ws/src/unbeatabot/unbeatabot/{wrist.py, board.py, fake_arm.py}. Metres and degrees.
 */

/** The Gen3 Lite's shoulder sits this far to the side of the base axis. */
export const SHOULDER_OFFSET = 0.067;
/** Joint 6 can turn this far either way. */
export const WRIST_LIMIT = 148.98;

const deg = (radians: number) => (radians * 180) / Math.PI;
export const wrap = (angle: number) => ((((angle + 180) % 360) + 360) % 360) - 180;

/** Joint 1 for a tool pointing straight down at (x, y), or null inside the shoulder offset. */
export function baseAngle(x: number, y: number): number | null {
  const r = Math.hypot(x, y);
  if (r < SHOULDER_OFFSET) return null;
  return wrap(deg(Math.atan2(y, x) + Math.asin(SHOULDER_OFFSET / r)));
}

/** Joint 6 the wrist needs for that spot and tool yaw. */
export function wristAngle(x: number, y: number, yaw: number): number | null {
  const base = baseAngle(x, y);
  return base === null ? null : wrap(180 + base - yaw);
}

export const wristReachable = (wrist: number | null, margin = 0) => wrist !== null && Math.abs(wrist) <= WRIST_LIMIT - margin;

/** The saved lab calibration (config/calibration.yaml): the board's outer corners in the arm's frame. */
export const BOARD = {
  corner1: [0.1829, -0.1592] as const,
  corner3: [0.1794, 0.1787] as const,
  corner7: [0.513, -0.1605] as const,
  size: 0.1115,
};

const unit = ([x, y]: readonly [number, number]): [number, number] => {
  const n = Math.hypot(x, y);
  return [x / n, y / n];
};

/** The centre of square 1 to 9: corner_1 + (col + 1/2) s r + (row + 1/2) s c, with r and c the unit vectors along the board's edges. */
export function squareCentre(square: number): [number, number] {
  const { corner1, corner3, corner7, size } = BOARD;
  const along = unit([corner3[0] - corner1[0], corner3[1] - corner1[1]]);
  const down = unit([corner7[0] - corner1[0], corner7[1] - corner1[1]]);
  const row = Math.floor((square - 1) / 3);
  const col = (square - 1) % 3;
  const u = (col + 0.5) * size;
  const v = (row + 0.5) * size;
  return [corner1[0] + u * along[0] + v * down[0], corner1[1] + u * along[1] + v * down[1]];
}

/** Measured on the lab arm: a /set_tool move takes the longer of the translation and the wrist turn. */
export const TOOL_OVERHEAD = 0.62;
export const TOOL_SPEED = 0.143;
export const WRIST_OVERHEAD = 1.0;
export const WRIST_SPEED = 14.3;

export function moveSeconds(distance: number, turn: number) {
  const translate = distance > 0.001 ? TOOL_OVERHEAD + distance / TOOL_SPEED : 0;
  const wrist = turn > 1 ? WRIST_OVERHEAD + turn / WRIST_SPEED : 0;
  return { translate, wrist, total: Math.max(translate, wrist) };
}
