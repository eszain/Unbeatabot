'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { AnimateIcon } from '@animate-ui/react/icons';
import {
  RotatingText,
  RotatingTextContainer,
} from '@animate-ui/react/primitives/texts/rotating';
import { SplittingText } from '@animate-ui/react/primitives/texts/splitting';
import { ease, ReducedMotionConfig } from '@animate-ui/react/utils/motion';
import { motion } from 'motion/react';
import Link from 'next/link';

import { DemoBoard } from '@/components/home/demo-board';
import { ArrowRight01 } from '@/registry/hugeicons/arrow-right-01';
import { Sparkles } from '@/registry/hugeicons/sparkles';

const rise = (index: number) => ({
  initial: { opacity: 0, y: 20, filter: 'blur(10px)' },
  animate: { opacity: 1, y: 0, filter: 'blur(0px)' },
  transition: { duration: 0.7, ease: ease.out, delay: 0.15 + index * 0.09 },
});

const PHRASES = ['never loses.', 'reads the board by camera.', 'places real pieces.', 'plays like a machine.'];

export function Hero() {
  return (
    <ReducedMotionConfig>
      <section className="mx-auto flex w-full max-w-[1200px] flex-col items-center gap-12 px-5 pt-32 text-center md:pt-40 lg:flex-row lg:justify-between lg:gap-16 lg:text-left">
        <div className="flex flex-col items-center lg:items-start">
          <motion.div {...rise(0)} className="mb-7">
            <AnimateIcon animateOnHover loop>
              <span className="inline-flex items-center gap-2 rounded-full bg-accent px-3 py-1.5 text-xs font-medium text-muted-foreground">
                <Sparkles size={14} />
                EECS 4421 · Kinova Gen3 Lite
              </span>
            </AnimateIcon>
          </motion.div>

          <h1 className="text-6xl font-semibold tracking-tight md:text-8xl">
            <SplittingText
              type="chars"
              text="Unbeatabot"
              delay={150}
              initial={{ opacity: 0, y: 28, filter: 'blur(12px)' }}
              animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
              transition={{ duration: 0.7, ease: ease.out }}
              stagger={0.045}
            />
          </h1>

          <motion.div {...rise(3)} className="mt-6 max-w-[34rem] text-xl text-balance text-muted-foreground md:text-2xl">
            A robot arm that{' '}
            <RotatingTextContainer
              text={PHRASES}
              duration={2600}
              delay={1400}
              align="start"
              style={{ display: 'inline-block', overflow: 'clip' }}
            >
              <RotatingText className="font-medium text-foreground" />
            </RotatingTextContainer>
          </motion.div>

          <motion.p {...rise(4)} className="mt-5 max-w-[32rem] text-base text-balance text-muted-foreground">
            Put your piece on the board and the arm answers with one of its own. Play X, go first, and see
            whether you can get a draw.
          </motion.p>

          <motion.div {...rise(5)} className="mt-9 flex flex-wrap justify-center gap-3 lg:justify-start">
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
              <Link href="/#how">How it works</Link>
            </Button>
          </motion.div>
        </div>

        <motion.div {...rise(4)} className="w-full max-w-[26rem] shrink-0">
          <div className="rounded-3xl border bg-card/50 p-5 shadow-sm">
            <DemoBoard />
          </div>
          <p className="mt-3 text-center text-xs text-muted-foreground">
            A careless X against the robot&apos;s O, playing itself.
          </p>
        </motion.div>
      </section>
    </ReducedMotionConfig>
  );
}
