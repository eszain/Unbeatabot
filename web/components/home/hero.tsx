'use client';

import { AnimateIcon } from '@animate-ui/react/icons';
import { Button } from '@animate-ui/react/primitives/buttons/button';
import { RotatingText, RotatingTextContainer } from '@animate-ui/react/primitives/texts/rotating';
import { ease, ReducedMotionConfig } from '@animate-ui/react/utils/motion';
import { motion } from 'motion/react';
import Link from 'next/link';

import { DemoBoard } from '@/components/home/demo-board';
import { useIntroDone } from '@/components/home/intro';
import { ArrowRight01 } from '@/registry/hugeicons/arrow-right-01';

const rise = (index: number, done: boolean) => ({
  initial: { opacity: 0, y: 20, filter: 'blur(10px)' },
  animate: done ? { opacity: 1, y: 0, filter: 'blur(0px)' } : { opacity: 0, y: 20, filter: 'blur(10px)' },
  transition: { duration: 0.7, ease: ease.out, delay: index * 0.09 },
});

const PHRASES = ['never loses.', 'sees the board.', 'places real pieces.', 'thinks ahead.'];

export function Hero() {
  const done = useIntroDone();
  return (
    <ReducedMotionConfig>
      <section className="mx-auto flex w-full max-w-[1200px] flex-col items-center gap-12 px-5 pt-36 text-center md:pt-44 lg:flex-row lg:justify-between lg:gap-16 lg:text-left">
        <div className="flex flex-col items-center lg:items-start">
          <motion.h1
            {...rise(0, done)}
            className="max-w-[40rem] text-5xl font-semibold tracking-tight text-balance md:text-6xl lg:text-7xl"
          >
            A robot arm that{' '}
            <RotatingTextContainer
              text={PHRASES}
              duration={2600}
              delay={1400}
              align="start"
              style={{ display: 'inline-block', overflow: 'clip' }}
            >
              <RotatingText className="text-muted-foreground" />
            </RotatingTextContainer>
          </motion.h1>

          <motion.p {...rise(2, done)} className="mt-7 max-w-[34rem] text-lg text-balance text-muted-foreground md:text-xl">
            Put your piece on the board and the arm answers with one of its own. You are X and you go first. Can you get
            a draw?
          </motion.p>

          <motion.div {...rise(3, done)} className="mt-9 flex flex-wrap justify-center gap-3 lg:justify-start">
            <Button
              asChild
              className="inline-flex h-11 items-center rounded-lg bg-primary px-6 text-base font-medium text-primary-foreground transition-colors hover:bg-primary/85"
            >
              <Link href="/play">
                <AnimateIcon animateOnHover asChild>
                  <span className="inline-flex items-center gap-2">
                    Play now
                    <ArrowRight01 size={18} />
                  </span>
                </AnimateIcon>
              </Link>
            </Button>
            <Button
              asChild
              className="inline-flex h-11 items-center rounded-lg bg-accent px-6 text-base font-medium transition-colors hover:bg-accent/70"
            >
              <Link href="/#how">See how it works</Link>
            </Button>
          </motion.div>
        </div>

        <motion.div {...rise(2, done)} className="w-full max-w-[26rem] shrink-0">
          <div className="rounded-3xl border bg-card/50 p-5 shadow-sm backdrop-blur">
            <DemoBoard />
          </div>
          <p className="mt-3 text-center text-xs text-muted-foreground">A careless X against the robot&apos;s O, playing itself.</p>
        </motion.div>
      </section>
    </ReducedMotionConfig>
  );
}
