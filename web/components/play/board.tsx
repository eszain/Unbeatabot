'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Particles, ParticlesEffect } from '@animate-ui/react/primitives/effects/particles';
import { cn } from 'cn';
import { AnimatePresence, motion } from 'motion/react';

import { Mark } from '@/components/play/marks';
import { winningLine } from '@/lib/game/engine';
import type { Result, Shape } from '@/lib/game/types';

const center = (square: number) => ({ x: (square % 3) * 100 + 50, y: Math.floor(square / 3) * 100 + 50 });

const LINE_TONE: Record<string, string> = {
  player: 'text-emerald-500',
  robot: 'text-rose-500',
  draw: 'text-muted-foreground',
};

export function Board({
  board,
  player = 'X',
  target = null,
  interactive = false,
  onPick,
  result = null,
  className,
}: {
  board: string;
  /** the shape you play: previewed when you hover an empty square */
  player?: Shape;
  /** the square the robot is about to fill */
  target?: number | null;
  interactive?: boolean;
  onPick?: (square: number) => void;
  result?: Result;
  className?: string;
}) {
  const win = winningLine(board);
  const winning = new Set(win?.line ?? []);
  return (
    <div className={cn('relative aspect-square w-full max-w-[26rem]', className)}>
      <div className="grid size-full grid-cols-3 grid-rows-3">
        {Array.from(board).map((cell, i) => {
          const square = i + 1;
          const empty = cell === ' ';
          const canPick = interactive && empty;
          return (
            <Button
              key={square}
              type="button"
              hoverScale={canPick ? 1.04 : 1}
              tapScale={canPick ? 0.96 : 1}
              disabled={!canPick}
              onClick={() => onPick?.(square)}
              aria-label={`Square ${square}, ${empty ? 'empty' : cell}`}
              className={cn(
                'group relative p-[16%] outline-none focus-visible:bg-accent/60 disabled:cursor-default',
                i % 3 < 2 && 'border-r border-border',
                i < 6 && 'border-b border-border',
                canPick && 'cursor-pointer hover:bg-accent/40',
              )}
            >
              {empty && (
                <span className="absolute top-2 left-3 text-xs text-muted-foreground/50 tabular-nums select-none">
                  {square}
                </span>
              )}
              {empty && canPick && (
                <span className="absolute inset-[16%] opacity-0 transition-opacity group-hover:opacity-25">
                  <Mark shape={player} still />
                </span>
              )}
              <AnimatePresence>
                {!empty && <Mark key={`${square}-${cell}`} shape={cell as Shape} />}
              </AnimatePresence>
              {target === square && empty && (
                <motion.span
                  aria-hidden="true"
                  className="absolute inset-2 rounded-xl border-2 border-sky-400/70"
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: [0.2, 1, 0.2], scale: [0.96, 1, 0.96] }}
                  transition={{ duration: 1.3, repeat: Infinity, ease: 'easeInOut' }}
                />
              )}
              {winning.has(i) && result === 'player' && (
                <Particles animate style={{ position: 'absolute', left: '50%', top: '50%', width: 0, height: 0 }}>
                  <ParticlesEffect
                    side="top"
                    count={10}
                    radius={56}
                    duration={1}
                    delay={0.5}
                    className="size-2 rounded-full bg-emerald-400"
                  />
                </Particles>
              )}
            </Button>
          );
        })}
      </div>
      {win && (
        <svg viewBox="0 0 300 300" className="pointer-events-none absolute inset-0 size-full" aria-hidden="true">
          <motion.line
            key={win.line.join('')}
            x1={center(win.line[0]).x}
            y1={center(win.line[0]).y}
            x2={center(win.line[2]).x}
            y2={center(win.line[2]).y}
            stroke="currentColor"
            strokeWidth={7}
            strokeLinecap="round"
            className={LINE_TONE[result ?? 'draw']}
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 1 }}
            transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1], delay: 0.35 }}
          />
        </svg>
      )}
    </div>
  );
}
