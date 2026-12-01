/** Game sounds, synthesized with the Web Audio API so there are no audio files to ship. */
export type Sound = 'player' | 'robot' | 'win' | 'lose' | 'draw' | 'help' | 'connect';

type Note = { f: number; at: number; len: number; type?: OscillatorType; gain?: number; to?: number };

const SOUNDS: Record<Sound, Note[]> = {
  // your piece lands: a short, bright tick
  player: [
    { f: 880, at: 0, len: 0.09, type: 'triangle' },
    { f: 1320, at: 0.05, len: 0.1, type: 'triangle', gain: 0.6 },
  ],
  // the robot's piece lands: lower, with a knock
  robot: [
    { f: 196, at: 0, len: 0.16, type: 'square', gain: 0.5, to: 140 },
    { f: 330, at: 0.07, len: 0.14, type: 'triangle' },
  ],
  // you win: a rising arpeggio
  win: [523.25, 659.25, 783.99, 1046.5, 1318.5].map((f, i) => ({ f, at: i * 0.11, len: 0.32, type: 'triangle' as const })),
  // the robot wins: a falling line
  lose: [440, 392, 349.23, 261.63].map((f, i) => ({ f, at: i * 0.17, len: 0.34, type: 'sawtooth' as const, gain: 0.5 })),
  // a draw: two even, level notes
  draw: [
    { f: 392, at: 0, len: 0.26, type: 'sine' },
    { f: 392, at: 0.3, len: 0.4, type: 'sine', gain: 0.8 },
  ],
  // the robot needs help
  help: [
    { f: 600, at: 0, len: 0.12, type: 'square', gain: 0.4 },
    { f: 600, at: 0.2, len: 0.12, type: 'square', gain: 0.4 },
  ],
  connect: [
    { f: 660, at: 0, len: 0.1, type: 'sine' },
    { f: 990, at: 0.09, len: 0.16, type: 'sine' },
  ],
};

let context: AudioContext | null = null;
let resuming: Promise<void> | null = null;
let enabled = true;
let volume = 0.6;

export const soundSettings = {
  get enabled() {
    return enabled;
  },
  set enabled(value: boolean) {
    enabled = value;
  },
  get volume() {
    return volume;
  },
  set volume(value: number) {
    volume = Math.min(1, Math.max(0, value));
  },
};

/** Browsers only start audio after a click: call this from one (it is cheap to call again). */
export function unlockAudio(): Promise<void> {
  if (typeof window === 'undefined') return Promise.resolve();
  const AudioContextClass =
    window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  context ??= new AudioContextClass();
  if (context.state !== 'suspended') return Promise.resolve();
  // The first click is allowed to resume audio, but resume() itself is asynchronous.  In a
  // player win or draw the game-state event can arrive before it settles, so share the pending
  // promise with playSound instead of losing that final cue.
  resuming ??= context.resume().catch(() => undefined).then(() => undefined).finally(() => {
    resuming = null;
  });
  return resuming;
}

export function playSound(sound: Sound) {
  if (!enabled || volume === 0 || !context) return;
  const audio = context;
  const play = () => {
    if (!enabled || volume === 0 || audio.state !== 'running') return;
    const start = audio.currentTime + 0.01;
    for (const note of SOUNDS[sound]) {
      const oscillator = audio.createOscillator();
      const envelope = audio.createGain();
      const peak = 0.25 * volume * (note.gain ?? 1);
      oscillator.type = note.type ?? 'sine';
      oscillator.frequency.setValueAtTime(note.f, start + note.at);
      if (note.to) oscillator.frequency.exponentialRampToValueAtTime(note.to, start + note.at + note.len);
      envelope.gain.setValueAtTime(0.0001, start + note.at);
      envelope.gain.exponentialRampToValueAtTime(peak, start + note.at + 0.012);
      envelope.gain.exponentialRampToValueAtTime(0.0001, start + note.at + note.len);
      oscillator.connect(envelope).connect(audio.destination);
      oscillator.start(start + note.at);
      oscillator.stop(start + note.at + note.len + 0.02);
    }
  };
  if (audio.state === 'suspended') {
    void unlockAudio().then(play);
  } else {
    play();
  }
}
