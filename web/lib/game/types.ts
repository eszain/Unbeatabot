/** The game as the game manager publishes it on /game_state (see the repo README). */
export type Shape = 'X' | 'O';
export type Cell = Shape | ' ';

export type GamePhase =
  | 'SETUP'
  | 'PLAYER_TURN'
  | 'ROBOT_TURN'
  | 'PICK_HELP'
  | 'PLACE_HELP'
  | 'BOARD_HELP'
  | 'GAME_OVER';

export type Result = 'player' | 'robot' | 'draw' | null;

export type GameState = {
  /** 9 characters, squares 1 to 9, row by row. */
  board: string;
  player: Shape;
  robot: Shape;
  state: GamePhase;
  robot_target: number | null;
  message: string;
  result: Result;
  score: { player: number; robot: number; draw: number };
};

export const EMPTY_STATE: GameState = {
  board: ' '.repeat(9),
  player: 'X',
  robot: 'O',
  state: 'SETUP',
  robot_target: null,
  message: '',
  result: null,
  score: { player: 0, robot: 0, draw: 0 },
};

export const HELP_PHASES: GamePhase[] = ['PICK_HELP', 'PLACE_HELP', 'BOARD_HELP'];

/** What the page shows while it is connecting to the robot and the camera. */
export type Status = {
  /** the game manager is publishing */
  game: boolean;
  /** the arm's services (or fake_arm) are up */
  arm: boolean;
  /** something is publishing /board_state: the camera is being read */
  camera: boolean;
  /** the board as the camera reads it, 9 characters, or null */
  seen: string | null;
};

export const NO_STATUS: Status = { game: false, arm: false, camera: false, seen: null };

export type Calibration = {
  source: 'robot' | 'demo';
  squareSize: number;
  tableZ: number;
  corners: Record<string, [number, number]>;
  tray: number;
};

export type Point3D = [number, number, number];

export type CalibrationStepStatus = 'pending' | 'recorded' | 'skipped';

export type CalibrationStep = {
  id: number;
  kind: 'board' | 'piece';
  role: string;
  shape?: Shape | null;
  required: boolean;
  status: CalibrationStepStatus;
  xyz?: Point3D | null;
};

export type CalibrationSession = {
  sessionId: string;
  steps: CalibrationStep[];
  currentIndex: number;
  boardCount: number;
  pieceCount: number;
  recordedBoard: number;
  recordedPieces: number;
  minBoard: number;
  canFinish: boolean;
  recorded?: { markerId: number; xyz: Point3D };
};

export type CalibrationStartRequest = {
  camera?: string;
  view?: string;
  markers?: Record<string, [number, number][]>;
};

export type CalibrationRecordRequest = {
  markerId?: number;
  xyz?: Point3D;
  sessionId?: string;
};

export type CalibrationSkipRequest = {
  markerId?: number;
  sessionId?: string;
};

export type CalibrationFinishRequest = {
  cameraAt?: Point3D;
  updateTeach?: boolean;
  sessionId?: string;
};

export type CalibrationRaisedError = {
  shape: Shape;
  flatMm: number;
  fixedMm: number;
};

export type CalibrationSummary = {
  squareSize: number;
  tableZ: number;
  tableSpreadMm?: number;
  worstBoardErrorMm?: number | null;
  worstSquareOffCentreMm?: number;
  camera?: number[] | null;
  xHeight?: number | null;
  oHeight?: number | null;
  raisedErrorsMm?: CalibrationRaisedError[];
  warnings?: string[];
};

export type CalibrationFinishResult = {
  ok: true;
  calibration: Calibration;
  summary: CalibrationSummary;
};

/** The one thing the page talks to: the real robot through the bridge, or the built-in demo. */
export interface GameSource {
  /** Connect. Resolves once the first game state has arrived; rejects with a readable reason. */
  connect(): Promise<void>;
  disconnect(): void;
  onState(listener: (state: GameState) => void): () => void;
  onStatus(listener: (status: Status) => void): () => void;
  playerMove(square: number): Promise<void>;
  newGame(): Promise<void>;
  resume(): Promise<void>;
  calibration(): Promise<Calibration>;
  startCalibration(options?: CalibrationStartRequest): Promise<CalibrationSession>;
  recordCalibration(options?: CalibrationRecordRequest): Promise<CalibrationSession>;
  skipCalibration(options?: CalibrationSkipRequest): Promise<CalibrationSession>;
  finishCalibration(options?: CalibrationFinishRequest): Promise<CalibrationFinishResult>;
}
