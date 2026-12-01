'use client';

import { cn } from 'cn';
import { motion } from 'motion/react';

import type { Shape } from '@/lib/game/types';

const ease = [0.22, 1, 0.36, 1] as const;

/** An X or an O that draws itself, stroke by stroke. `still` shows it already drawn (hover previews). */
export function Mark({
  shape,
  still = false,
  className,
}: {
  shape: Shape;
  still?: boolean;
  className?: string;
}) {
  const draw = (delay: number) =>
    still
      ? {}
      : {
          initial: { pathLength: 0, opacity: 0 },
          animate: { pathLength: 1, opacity: 1 },
          transition: { duration: 0.45, ease, delay },
        };
  return (
    <svg
      viewBox="0 0 100 100"
      fill="none"
      strokeWidth={9}
      strokeLinecap="round"
      aria-hidden="true"
      className={cn('size-full', shape === 'X' ? 'text-foreground' : 'text-sky-500', className)}
      stroke="currentColor"
    >
      {shape === 'X' ? (
        <>
          <motion.path d="M26 26 L74 74" {...draw(0)} />
          <motion.path d="M74 26 L26 74" {...draw(0.22)} />
        </>
      ) : (
        <motion.circle cx="50" cy="50" r="25" {...draw(0)} />
      )}
    </svg>
  );
}
