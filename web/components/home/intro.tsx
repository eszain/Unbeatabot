'use client';

import { ease, useShouldReduceMotion } from '@animate-ui/react/utils/motion';
import { cn } from 'cn';
import { AnimatePresence, motion } from 'motion/react';
import { createContext, use, useEffect, useState, type ReactNode } from 'react';

const DRAW = 1.1;
const FILL = 0.45;
const HOLD = 0.35;
const GLIDE = 0.75;

/** How the logo glides from the middle of the screen into the header. */
export const LOGO_GLIDE = { type: 'spring', stiffness: 150, damping: 24, mass: 0.9 } as const;

const IntroContext = createContext({ playing: false, done: true });

/** True once the intro has finished (and on pages without one). */
export function useIntroDone() {
  return use(IntroContext).done;
}

/** True while the logo is still in the middle of the screen. */
export function useIntroPlaying() {
  return use(IntroContext).playing;
}

const GRID = ['M12 4v24', 'M20 4v24', 'M4 12h24', 'M4 20h24'];

/** The mark and the name. With `draw`, the grid draws itself and the name fades in. */
export function FullLogo({ draw = false, className }: { draw?: boolean; className?: string }) {
  return (
    <svg viewBox="0 0 176 32" aria-hidden="true" className={cn('block', className)}>
      {GRID.map((d, index) => (
        <motion.path
          key={d}
          d={d}
          stroke="currentColor"
          strokeWidth={2.4}
          strokeLinecap="round"
          fill="none"
          initial={draw ? { pathLength: 0 } : false}
          animate={{ pathLength: 1 }}
          transition={{ duration: DRAW - 0.15 * index, delay: index * 0.12, ease: 'easeInOut' }}
        />
      ))}
      <motion.circle
        cx={16}
        cy={16}
        r={2.6}
        fill="currentColor"
        initial={draw ? { scale: 0, opacity: 0 } : false}
        animate={{ scale: 1, opacity: 1 }}
        style={{ transformOrigin: '16px 16px' }}
        transition={{ delay: DRAW - 0.1, duration: FILL, ease: ease.out }}
      />
      <motion.text
        x={42}
        y={24}
        fill="currentColor"
        fontSize={24}
        fontWeight={600}
        letterSpacing={-0.4}
        style={{ fontFamily: 'inherit' }}
        initial={draw ? { opacity: 0 } : false}
        animate={{ opacity: 1 }}
        transition={{ delay: DRAW - 0.2, duration: FILL + 0.2, ease: ease.out }}
      >
        Unbeatabot
      </motion.text>
    </svg>
  );
}

/** Plays the intro: the logo draws in the middle of the screen, then glides into the header (layoutId "home-logo"). */
export function IntroProvider({ children }: { children: ReactNode }) {
  const reduce = useShouldReduceMotion();
  const [playing, setPlaying] = useState(true);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (reduce) return;
    const root = document.documentElement;
    root.style.overflow = 'hidden';
    const glide = setTimeout(() => setPlaying(false), (DRAW + FILL + HOLD) * 1000);
    const finish = setTimeout(
      () => {
        root.style.overflow = '';
        setDone(true);
      },
      (DRAW + FILL + HOLD + GLIDE * 0.45) * 1000,
    );
    return () => {
      clearTimeout(glide);
      clearTimeout(finish);
      root.style.overflow = '';
    };
  }, [reduce]);

  const intro = playing && !reduce;

  return (
    <IntroContext value={{ playing: intro, done: done || Boolean(reduce) }}>
      <AnimatePresence>
        {intro && (
          <motion.div
            key="intro"
            aria-hidden="true"
            className="fixed inset-0 z-[60] flex items-center justify-center bg-background motion-reduce:hidden"
            exit={{ opacity: 0, transition: { duration: GLIDE * 0.8, ease: ease.out } }}
          />
        )}
      </AnimatePresence>
      {intro && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed inset-0 z-[61] flex items-center justify-center motion-reduce:hidden"
        >
          <motion.div layoutId="home-logo" transition={{ layout: LOGO_GLIDE }} className="w-[min(70vw,460px)] text-foreground">
            <FullLogo draw />
          </motion.div>
        </div>
      )}
      {children}
    </IntroContext>
  );
}
