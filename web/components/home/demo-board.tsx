'use client';

import { useEffect, useState } from 'react';

import { Board } from '@/components/play/board';
import { bestMove, isDraw, legalMoves, winner } from '@/lib/game/engine';
import type { Result } from '@/lib/game/types';

const BLANK = ' '.repeat(9);

/** A board that plays itself for the landing page: a careless X against the robot's minimax O. */
export function DemoBoard({ className }: { className?: string }) {
  const [board, setBoard] = useState(BLANK);
  const finished = Boolean(winner(board)) || isDraw(board);
  const xTurn = [...board].filter((c) => c !== ' ').length % 2 === 0;

  useEffect(() => {
    const timer = setTimeout(
      () => {
        if (finished) return setBoard(BLANK);
        const moves = legalMoves(board);
        const square = xTurn ? moves[Math.floor(Math.random() * moves.length)] : bestMove(board, 'O');
        setBoard(board.slice(0, square - 1) + (xTurn ? 'X' : 'O') + board.slice(square));
      },
      finished ? 2600 : xTurn ? 900 : 1100,
    );
    return () => clearTimeout(timer);
  }, [board, finished, xTurn]);

  const win = winner(board);
  const result: Result = !finished ? null : win === 'X' ? 'player' : win === 'O' ? 'robot' : 'draw';
  return <Board board={board} result={result} className={className} />;
}
