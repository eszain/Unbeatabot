'use client';

import { useCallback, useEffect, useRef, useState } from 'react';

import { BridgeSource } from './bridge-source';
import { DemoSource } from './demo-source';
import {
  EMPTY_STATE,
  NO_STATUS,
  type Calibration,
  type GameSource,
  type GameState,
  type Status,
} from './types';

export type Mode = 'robot' | 'demo';
export type Connection = 'idle' | 'connecting' | 'connected' | 'failed';

const reason = (error: unknown) => (error instanceof Error ? error.message : String(error));

/** One connection to a game (the real robot or the demo) and everything the pages show from it. */
export function useGame() {
  const source = useRef<GameSource | null>(null);
  const [mode, setMode] = useState<Mode>('demo');
  const [connection, setConnection] = useState<Connection>('idle');
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>(NO_STATUS);
  const [state, setState] = useState<GameState>(EMPTY_STATE);
  const [calibration, setCalibration] = useState<Calibration | null>(null);

  const disconnect = useCallback(() => {
    source.current?.disconnect();
    source.current = null;
    setConnection('idle');
    setStatus(NO_STATUS);
    setState(EMPTY_STATE);
    setCalibration(null);
  }, []);

  const connect = useCallback(async (next: Mode, bridgeUrl: string) => {
    source.current?.disconnect();
    const game = next === 'demo' ? new DemoSource() : new BridgeSource(bridgeUrl);
    source.current = game;
    setMode(next);
    setConnection('connecting');
    setError(null);
    setStatus(NO_STATUS);
    setState(EMPTY_STATE);
    setCalibration(null);
    game.onState(setState);
    game.onStatus(setStatus);
    try {
      await game.connect();
      if (source.current === game) setConnection('connected');
    } catch (failure) {
      if (source.current !== game) return;
      game.disconnect();
      setConnection('failed');
      setError(reason(failure));
    }
  }, []);

  const attempt = useCallback(async (action: (game: GameSource) => Promise<void>) => {
    try {
      if (source.current) await action(source.current);
    } catch (failure) {
      setError(reason(failure));
    }
  }, []);

  const loadCalibration = useCallback(async () => {
    try {
      if (source.current) setCalibration(await source.current.calibration());
    } catch (failure) {
      setCalibration(null);
      setError(reason(failure));
    }
  }, []);

  useEffect(() => () => source.current?.disconnect(), []);

  return {
    mode,
    connection,
    error,
    status,
    state,
    calibration,
    connect,
    disconnect,
    loadCalibration,
    move: (square: number) => attempt((game) => game.playerMove(square)),
    newGame: () => attempt((game) => game.newGame()),
    resume: () => attempt((game) => game.resume()),
  };
}

export type GameApi = ReturnType<typeof useGame>;
