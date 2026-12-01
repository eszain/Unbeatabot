/** Tic-tac-toe rules and move choice: the same as ros2_ws/src/unbeatabot/unbeatabot/game.py. */
import type { Shape } from './types';

export const EMPTY = ' ';
export const LINES: readonly [number, number, number][] = [
  [0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6],
];

export const other = (player: Shape): Shape => (player === 'X' ? 'O' : 'X');

/** The winning line (0-based squares) and who won, or null. */
export function winningLine(board: string): { shape: Shape; line: [number, number, number] } | null {
  for (const line of LINES) {
    const [a, b, c] = line;
    if (board[a] !== EMPTY && board[a] === board[b] && board[a] === board[c]) {
      return { shape: board[a] as Shape, line };
    }
  }
  return null;
}

export const winner = (board: string): Shape | null => winningLine(board)?.shape ?? null;
export const isDraw = (board: string) => !board.includes(EMPTY) && !winner(board);
export const legalMoves = (board: string) =>
  [...board].flatMap((cell, i) => (cell === EMPTY ? [i + 1] : []));

const cache = new Map<string, number>();

/** Minimax value for `me`: +1 win, 0 draw, -1 loss, faster wins score higher. */
function score(board: string, toMove: Shape, me: Shape): number {
  const key = `${board}${toMove}${me}`;
  const known = cache.get(key);
  if (known !== undefined) return known;
  const win = winner(board);
  let value: number;
  if (win) {
    value = (win === me ? 1 : -1) * (1 + [...board].filter((c) => c === EMPTY).length);
  } else if (!board.includes(EMPTY)) {
    value = 0;
  } else {
    const scores = legalMoves(board).map((sq) =>
      score(board.slice(0, sq - 1) + toMove + board.slice(sq), other(toMove), me),
    );
    value = toMove === me ? Math.max(...scores) : Math.min(...scores);
  }
  cache.set(key, value);
  return value;
}

/** The square (1-9) `player` should play next. */
export function bestMove(board: string, player: Shape): number {
  let best = 0;
  let bestScore = -Infinity;
  for (const sq of legalMoves(board)) {
    const s = score(board.slice(0, sq - 1) + player + board.slice(sq), other(player), player);
    if (s > bestScore) {
      best = sq;
      bestScore = s;
    }
  }
  return best;
}
