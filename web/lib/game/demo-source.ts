/**
 * A pretend robot for trying the game without hardware. It follows the same rules as the real game
 * manager (you are X and move first, the robot is O and plays minimax) and publishes the same
 * /game_state shape, including the robot taking a while to pick up and place its piece.
 */
import { bestMove, isDraw, legalMoves, winner } from './engine';
import {
  EMPTY_STATE,
  type Calibration,
  type GameSource,
  type GameState,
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

export class DemoSource implements GameSource {
  private state: GameState = { ...EMPTY_STATE, score: { ...EMPTY_STATE.score } };
  private stateListeners = new Set<(state: GameState) => void>();
  private statusListeners = new Set<(status: Status) => void>();
  private timers = new Set<ReturnType<typeof setTimeout>>();
  private closed = false;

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
    return SAMPLE_CALIBRATION;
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
