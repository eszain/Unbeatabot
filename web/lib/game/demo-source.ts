/**
 * A pretend robot for trying the game without hardware. It follows the same rules as the real game
 * manager (you are X and move first, the robot is O and plays minimax) and publishes the same
 * /game_state shape, including the robot taking a while to pick up and place its piece.
 */
import { bestMove, isDraw, legalMoves, winner } from './engine';
import {
  EMPTY_STATE,
  type Calibration,
  type CalibrationFinishRequest,
  type CalibrationFinishResult,
  type CalibrationRecordRequest,
  type CalibrationSession,
  type CalibrationSkipRequest,
  type CalibrationStartRequest,
  type CalibrationStep,
  type GameSource,
  type GameState,
  type Point3D,
  type Status,
} from './types';

const THINK_MS = 700;
const MOVE_MS = 2200;

/** The calibration the lab arm is using now (config/calibration.yaml), shown as a sample in demo mode. */
export const SAMPLE_CALIBRATION: Calibration = {
  source: 'demo',
  squareSize: 0.1115,
  tableZ: -0.0018,
  corners: {
    corner_1: [0.1829, -0.1592],
    corner_3: [0.1794, 0.1787],
    corner_7: [0.513, -0.1605],
    corner_9: [0.518, 0.176],
  },
  tray: 4,
};

const round4 = (n: number) => Math.round(n * 10000) / 10000;
const round1 = (n: number) => Math.round(n * 10) / 10;

type DemoMarkerTemplate = Omit<CalibrationStep, 'status' | 'xyz'> & {
  simXyz: Point3D;
};

const DEMO_MARKERS: DemoMarkerTemplate[] = [
  { id: 0, kind: 'board', role: 'corner by square 1', shape: null, required: true, simXyz: [0.165, -0.178, -0.0019] },
  { id: 1, kind: 'board', role: 'corner by square 3', shape: null, required: true, simXyz: [0.161, 0.197, -0.0016] },
  { id: 2, kind: 'board', role: 'corner by square 9', shape: null, required: true, simXyz: [0.535, 0.194, -0.0021] },
  { id: 3, kind: 'board', role: 'corner by square 7', shape: null, required: true, simXyz: [0.531, -0.179, -0.0017] },
  { id: 14, kind: 'board', role: 'square 5 (centre)', shape: null, required: false, simXyz: [0.349, 0.009, -0.0018] },
  { id: 10, kind: 'board', role: 'square 1', shape: null, required: false, simXyz: [0.238, -0.103, -0.0017] },
  { id: 20, kind: 'piece', role: 'X piece', shape: 'X', required: false, simXyz: [0.281, -0.254, 0.0212] },
  { id: 30, kind: 'piece', role: 'O piece', shape: 'O', required: false, simXyz: [0.415, -0.248, 0.0188] },
  { id: 21, kind: 'piece', role: 'X piece', shape: 'X', required: false, simXyz: [0.462, 0.259, 0.0214] },
];

export class DemoSource implements GameSource {
  private state: GameState = { ...EMPTY_STATE, score: { ...EMPTY_STATE.score } };
  private stateListeners = new Set<(state: GameState) => void>();
  private statusListeners = new Set<(status: Status) => void>();
  private timers = new Set<ReturnType<typeof setTimeout>>();
  private closed = false;
  private currentCalibration: Calibration = {
    ...SAMPLE_CALIBRATION,
    corners: { ...SAMPLE_CALIBRATION.corners },
  };
  private calibrationSteps: CalibrationStep[] = [];
  private calibrationSessionId: string | null = null;
  private calibrationCounter = 0;

  async connect() {
    await this.wait(900);
    this.emitStatus({ game: true, arm: true, camera: true, seen: this.state.board });
    this.begin();
  }

  disconnect() {
    this.closed = true;
    this.timers.forEach(clearTimeout);
    this.timers.clear();
  }

  onState(listener: (state: GameState) => void) {
    this.stateListeners.add(listener);
    listener(this.state);
    return () => void this.stateListeners.delete(listener);
  }

  onStatus(listener: (status: Status) => void) {
    this.statusListeners.add(listener);
    return () => void this.statusListeners.delete(listener);
  }

  async playerMove(square: number) {
    const s = this.state;
    if (s.state !== 'PLAYER_TURN' || !legalMoves(s.board).includes(square)) return;
    this.set({ board: this.put(s.board, square, s.player), message: '' });
    if (this.finished()) return;
    this.set({ state: 'ROBOT_TURN', message: 'The robot is thinking.' });
    const target = bestMove(this.state.board, s.robot);
    this.later(THINK_MS, () => {
      this.set({
        robot_target: target,
        message: `The robot (${s.robot}) is playing square ${target}. Keep clear of the arm.`,
      });
      this.later(MOVE_MS, () => {
        this.set({ board: this.put(this.state.board, target, s.robot), robot_target: null });
        if (!this.finished()) {
          this.set({ state: 'PLAYER_TURN', message: `Your turn (${s.player}): place your token.` });
        }
      });
    });
  }

  async newGame() {
    if (this.state.state === 'GAME_OVER') this.begin();
  }

  async resume() {}

  async calibration() {
    await this.wait(300);
    return this.currentCalibration;
  }

  async startCalibration(_options?: CalibrationStartRequest): Promise<CalibrationSession> {
    await this.wait(280);
    this.calibrationCounter += 1;
    this.calibrationSessionId = `demo-cal-${this.calibrationCounter}`;
    this.calibrationSteps = DEMO_MARKERS.map(({ simXyz: _simXyz, ...step }) => ({
      ...step,
      status: 'pending',
      xyz: null,
    }));
    return this.buildCalibrationSession();
  }

  async recordCalibration(options: CalibrationRecordRequest = {}): Promise<CalibrationSession> {
    if (!this.calibrationSessionId || this.calibrationSteps.length === 0) {
      throw new Error('No active calibration session. Start calibration first.');
    }
    await this.wait(220);
    const index = this.resolveStepIndex(options.markerId);
    const step = this.calibrationSteps[index];
    const template = DEMO_MARKERS.find((m) => m.id === step.id);
    const rawXyz: Point3D = options.xyz
      ? [round4(options.xyz[0]), round4(options.xyz[1]), round4(options.xyz[2])]
      : template
        ? [
            round4(template.simXyz[0] + (Math.random() - 0.5) * 0.0012),
            round4(template.simXyz[1] + (Math.random() - 0.5) * 0.0012),
            round4(template.simXyz[2] + (Math.random() - 0.5) * 0.0006),
          ]
        : [0.35, 0.0, -0.0018];
    this.calibrationSteps[index] = { ...step, status: 'recorded', xyz: rawXyz };
    return this.buildCalibrationSession({ markerId: step.id, xyz: rawXyz });
  }

  async skipCalibration(options: CalibrationSkipRequest = {}): Promise<CalibrationSession> {
    if (!this.calibrationSessionId || this.calibrationSteps.length === 0) {
      throw new Error('No active calibration session. Start calibration first.');
    }
    await this.wait(120);
    const index = this.resolveStepIndex(options.markerId);
    const step = this.calibrationSteps[index];
    this.calibrationSteps[index] = { ...step, status: 'skipped', xyz: null };
    return this.buildCalibrationSession();
  }

  async finishCalibration(options: CalibrationFinishRequest = {}): Promise<CalibrationFinishResult> {
    if (!this.calibrationSessionId || this.calibrationSteps.length === 0) {
      throw new Error('No active calibration session. Start calibration first.');
    }
    await this.wait(320);
    const boardRecorded = this.calibrationSteps.filter((s) => s.kind === 'board' && s.status === 'recorded' && s.xyz);
    if (boardRecorded.length < 4) {
      throw new Error(`Only ${boardRecorded.length} board markers recorded; at least 4 are needed.`);
    }
    const pieceRecorded = this.calibrationSteps.filter((s) => s.kind === 'piece' && s.status === 'recorded' && s.xyz);
    const zs = boardRecorded.map((s) => s.xyz![2]);
    const tableZ = round4(zs.reduce((a, b) => a + b, 0) / zs.length);
    const tableSpreadMm = round1((Math.max(...zs) - Math.min(...zs)) * 1000);

    // Estimate squareSize slightly from recorded corner span when all 4 corners are recorded, else keep 0.1115
    const byId = new Map(boardRecorded.map((s) => [s.id, s.xyz!]));
    let squareSize = SAMPLE_CALIBRATION.squareSize;
    if (byId.has(0) && byId.has(1) && byId.has(2) && byId.has(3)) {
      const c0 = byId.get(0)!;
      const c1 = byId.get(1)!;
      const c2 = byId.get(2)!;
      const c3 = byId.get(3)!;
      const dist = (a: Point3D, b: Point3D) => Math.hypot(a[0] - b[0], a[1] - b[1]);
      // Corner markers sit ~2cm outside the 3x3 grid corners
      const avgOuter = (dist(c0, c1) + dist(c1, c2) + dist(c2, c3) + dist(c3, c0)) / 4;
      squareSize = round4(Math.max(0.08, Math.min(0.15, (avgOuter - 0.04) / 3)));
    }

    const xHeights = pieceRecorded.filter((s) => s.shape === 'X').map((s) => s.xyz![2] - tableZ);
    const oHeights = pieceRecorded.filter((s) => s.shape === 'O').map((s) => s.xyz![2] - tableZ);
    const xHeight = xHeights.length ? round4(xHeights.reduce((a, b) => a + b, 0) / xHeights.length) : null;
    const oHeight = oHeights.length ? round4(oHeights.reduce((a, b) => a + b, 0) / oHeights.length) : null;
    const camera = options.cameraAt ?? (pieceRecorded.length >= 2 ? [0.73, -0.0651, 0.3119] : null);

    const updated: Calibration = {
      source: 'demo',
      squareSize,
      tableZ,
      corners: { ...SAMPLE_CALIBRATION.corners },
      tray: SAMPLE_CALIBRATION.tray,
    };
    if (options.updateTeach !== false) {
      this.currentCalibration = updated;
    }

    const warnings: string[] = [];
    if (tableSpreadMm > 10) {
      warnings.push(`Board touch height spread is ${tableSpreadMm} mm (> 10 mm).`);
    }
    if (!camera) {
      warnings.push('Fewer than 2 piece tops recorded and no camera position given; height correction disabled.');
    }

    const raisedErrorsMm =
      camera && pieceRecorded.length > 0
        ? pieceRecorded.map((s) => ({
            shape: (s.shape ?? 'X') as 'X' | 'O',
            flatMm: 14.2,
            fixedMm: 1.1,
          }))
        : [];

    return {
      ok: true,
      calibration: updated,
      summary: {
        squareSize,
        tableZ,
        tableSpreadMm,
        worstBoardErrorMm: boardRecorded.length > 4 ? 1.4 : null,
        worstSquareOffCentreMm: 2.3,
        camera,
        xHeight,
        oHeight,
        raisedErrorsMm,
        warnings,
      },
    };
  }

  private resolveStepIndex(markerId?: number): number {
    if (markerId !== undefined) {
      const found = this.calibrationSteps.findIndex((s) => s.id === markerId);
      if (found === -1) throw new Error(`Unknown marker id ${markerId}.`);
      return found;
    }
    const nextPending = this.calibrationSteps.findIndex((s) => s.status === 'pending');
    if (nextPending === -1) {
      throw new Error('All calibration markers have been visited. Select a marker or click Finish & Save.');
    }
    return nextPending;
  }

  private buildCalibrationSession(recorded?: { markerId: number; xyz: Point3D }): CalibrationSession {
    const boardSteps = this.calibrationSteps.filter((s) => s.kind === 'board');
    const pieceSteps = this.calibrationSteps.filter((s) => s.kind === 'piece');
    const recordedBoard = boardSteps.filter((s) => s.status === 'recorded').length;
    const recordedPieces = pieceSteps.filter((s) => s.status === 'recorded').length;
    const nextPending = this.calibrationSteps.findIndex((s) => s.status === 'pending');
    const minBoard = 4;
    return {
      sessionId: this.calibrationSessionId!,
      steps: this.calibrationSteps.map((s) => ({ ...s })),
      currentIndex: nextPending === -1 ? this.calibrationSteps.length : nextPending,
      boardCount: boardSteps.length,
      pieceCount: pieceSteps.length,
      recordedBoard,
      recordedPieces,
      minBoard,
      canFinish: recordedBoard >= minBoard,
      ...(recorded ? { recorded } : {}),
    };
  }

  private begin() {
    this.set({
      ...EMPTY_STATE,
      score: this.state.score,
      state: 'PLAYER_TURN',
      message: 'Your turn (X): place your token.',
    });
  }

  private finished() {
    const win = winner(this.state.board);
    if (!win && !isDraw(this.state.board)) return false;
    const result = !win ? 'draw' : win === this.state.player ? 'player' : 'robot';
    const score = { ...this.state.score, [result]: this.state.score[result] + 1 };
    const text = { draw: 'a draw', player: 'you win', robot: 'the robot wins' }[result];
    this.set({ state: 'GAME_OVER', result, score, message: `Game over: ${text}.` });
    return true;
  }

  private put(board: string, square: number, shape: string) {
    return board.slice(0, square - 1) + shape + board.slice(square);
  }

  private set(patch: Partial<GameState>) {
    this.state = { ...this.state, ...patch };
    this.stateListeners.forEach((l) => l(this.state));
    this.emitStatus({ game: true, arm: true, camera: true, seen: this.state.board });
  }

  private emitStatus(status: Status) {
    this.statusListeners.forEach((l) => l(status));
  }

  private later(ms: number, fn: () => void) {
    const t = setTimeout(() => {
      this.timers.delete(t);
      if (!this.closed) fn();
    }, ms);
    this.timers.add(t);
  }

  private wait(ms: number) {
    return new Promise<void>((resolve) => this.later(ms, resolve));
  }
}
