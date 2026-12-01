'use client';

import { useEffect, useRef } from 'react';

import { playSound } from './sounds';
import { HELP_PHASES, type GameState } from './types';

/** Plays a sound after each turn, and when the game is won, lost, drawn or needs help. */
export function useGameSounds(state: GameState) {
  const previous = useRef<GameState | null>(null);

  useEffect(() => {
    const before = previous.current;
    previous.current = state;
    if (!before) return;

    // a new piece on the board: whose was it?
    for (let i = 0; i < 9; i++) {
      if (before.board[i] === ' ' && state.board[i] !== ' ') {
        playSound(state.board[i] === state.player ? 'player' : 'robot');
      }
    }

    if (state.result && state.result !== before.result) {
      // wait for the last piece's sound to land first
      const sound = state.result === 'player' ? 'win' : state.result === 'robot' ? 'lose' : 'draw';
      const timer = setTimeout(() => playSound(sound), 450);
      return () => clearTimeout(timer);
    }
    if (HELP_PHASES.includes(state.state) && !HELP_PHASES.includes(before.state)) playSound('help');
  }, [state]);
}
