// Run: node --experimental-strip-types lib/game/engine.selftest.mjs  (checks the port against game.py's behaviour)
import { bestMove, winner, isDraw, legalMoves, winningLine } from './engine.ts';

const assert = (ok, what) => { if (!ok) { console.error('FAIL', what); process.exit(1); } };
assert(bestMove('XX       ', 'O') === 3, 'O blocks the top row');
assert(bestMove('OO XX    ', 'O') === 3, 'O takes its own win before blocking');
assert(bestMove('         ', 'X') >= 1, 'first move exists');
assert(winner('XXX      ') === 'X' && winner('O  O  O  ') === 'O' && winner('X   X   X') === 'X', 'winner');
assert(isDraw('XOXXOOOXX') && !isDraw('XXXOO    '), 'draw');
assert(legalMoves('X   O    ').length === 7, 'legal moves');
assert(JSON.stringify(winningLine('  O O O  ')?.line) === '[2,4,6]', 'win line');
// the robot as O never loses to any X strategy: play every X move sequence
let games = 0, robotLosses = 0;
const play = (board, toMove) => {
  const w = winner(board);
  if (w || isDraw(board)) { games++; if (w === 'X') robotLosses++; return; }
  if (toMove === 'X') for (const sq of legalMoves(board)) play(board.slice(0, sq - 1) + 'X' + board.slice(sq), 'O');
  else { const sq = bestMove(board, 'O'); play(board.slice(0, sq - 1) + 'O' + board.slice(sq), 'X'); }
};
play(' '.repeat(9), 'X');
assert(robotLosses === 0, `robot lost ${robotLosses} of ${games}`);
console.log(`ok: ${games} games against every X, robot never lost`);
