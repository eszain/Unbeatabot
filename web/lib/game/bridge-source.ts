/** The real robot, through ros2_ws/src/unbeatabot/unbeatabot/web_bridge.py (HTTP and Server-Sent Events). */
import {
  NO_STATUS,
  type Calibration,
  type CalibrationFinishRequest,
  type CalibrationFinishResult,
  type CalibrationRecordRequest,
  type CalibrationSession,
  type CalibrationSkipRequest,
  type CalibrationStartRequest,
  type GameSource,
  type GameState,
  type Status,
} from './types';

export const DEFAULT_BRIDGE_URL = 'http://localhost:8780';
const CONNECT_TIMEOUT_MS = 6000;

export class BridgeSource implements GameSource {
  private events: EventSource | null = null;
  private stateListeners = new Set<(state: GameState) => void>();
  private statusListeners = new Set<(status: Status) => void>();
  private lastState: GameState | null = null;
  private lastStatus: Status = NO_STATUS;
  private base: string;

  constructor(url: string = DEFAULT_BRIDGE_URL) {
    this.base = url.replace(/\/+$/, '');
  }

  connect() {
    return new Promise<void>((resolve, reject) => {
      const events = new EventSource(`${this.base}/api/events`);
      this.events = events;
      const fail = (why: string) => {
        events.close();
        this.events = null;
        reject(new Error(why));
      };
      const timer = setTimeout(
        () => fail(`The bridge at ${this.base} did not answer. Is web_bridge running?`),
        CONNECT_TIMEOUT_MS,
      );
      let opened = false;
      events.onopen = () => {
        opened = true;
      };
      events.onerror = () => {
        if (!opened) {
          clearTimeout(timer);
          fail(`Cannot reach the bridge at ${this.base}. Is web_bridge running, and is the address right?`);
        }
      };
      events.addEventListener('status', (event) => {
        this.lastStatus = JSON.parse((event as MessageEvent<string>).data) as Status;
        this.statusListeners.forEach((l) => l(this.lastStatus));
        // connected means the bridge answered; whether the game manager is up is shown on the page
        if (opened) {
          clearTimeout(timer);
          resolve();
        }
      });
      events.addEventListener('state', (event) => {
        this.lastState = JSON.parse((event as MessageEvent<string>).data) as GameState;
        this.stateListeners.forEach((l) => l(this.lastState!));
      });
    });
  }

  disconnect() {
    this.events?.close();
    this.events = null;
  }

  onState(listener: (state: GameState) => void) {
    this.stateListeners.add(listener);
    if (this.lastState) listener(this.lastState);
    return () => void this.stateListeners.delete(listener);
  }

  onStatus(listener: (status: Status) => void) {
    this.statusListeners.add(listener);
    listener(this.lastStatus);
    return () => void this.statusListeners.delete(listener);
  }

  playerMove(square: number) {
    return this.post('/api/player_move', { square });
  }

  newGame() {
    return this.post('/api/new_game');
  }

  resume() {
    return this.post('/api/resume');
  }

  async calibration(): Promise<Calibration> {
    const response = await fetch(`${this.base}/api/calibration`);
    if (!response.ok) throw new Error(((await response.json()) as { error?: string }).error ?? 'no calibration');
    return (await response.json()) as Calibration;
  }

  startCalibration(options: CalibrationStartRequest = {}): Promise<CalibrationSession> {
    return this.postJson<CalibrationSession>('/api/calibration/start', options);
  }

  recordCalibration(options: CalibrationRecordRequest = {}): Promise<CalibrationSession> {
    return this.postJson<CalibrationSession>('/api/calibration/record', options);
  }

  skipCalibration(options: CalibrationSkipRequest = {}): Promise<CalibrationSession> {
    return this.postJson<CalibrationSession>('/api/calibration/skip', options);
  }

  finishCalibration(options: CalibrationFinishRequest = {}): Promise<CalibrationFinishResult> {
    return this.postJson<CalibrationFinishResult>('/api/calibration/finish', options);
  }

  private async post(path: string, body: object = {}) {
    await this.postJson(path, body);
  }

  private async postJson<T = unknown>(path: string, body: object = {}): Promise<T> {
    const response = await fetch(`${this.base}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const text = await response.text();
    let payload: unknown = {};
    try {
      payload = text ? JSON.parse(text) : {};
    } catch {
      payload = {};
    }
    if (!response.ok) {
      const error = (payload as { error?: string })?.error;
      throw new Error(error ?? `HTTP ${response.status}`);
    }
    return payload as T;
  }
}
