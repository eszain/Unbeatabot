'use client';

import { AnimateIcon } from '@animate-ui/react/icons';
import {
  Tabs,
  TabsContent,
  TabsContents,
  TabsHighlight,
  TabsHighlightItem,
  TabsList,
  TabsTrigger,
} from '@animate-ui/react/primitives/tabs';
import { CountingNumber } from '@animate-ui/react/primitives/texts/counting-number';
import { SplittingText } from '@animate-ui/react/primitives/texts/splitting';
import { ease } from '@animate-ui/react/utils/motion';
import { motion } from 'motion/react';
import { useState } from 'react';

import { Notification01 } from '@/registry/hugeicons/notification-01';
import { Clapperboard } from '@/registry/hugeicons/clapperboard';
import { Settings02 } from '@/registry/hugeicons/settings-02';
import { Sent } from '@/registry/hugeicons/sent';

const STEPS = [
  {
    id: 'place',
    title: 'You place a piece',
    Icon: Sent,
    text: 'You play X and you go first. Put one of your foam pieces on any empty square, then take your hand away from the board.',
  },
  {
    id: 'see',
    title: 'The camera sees it',
    Icon: Clapperboard,
    text: 'A camera above the table reads the printed markers on the squares and pieces. Once the board has been still for a moment your move counts. You can also just click the square on screen.',
  },
  {
    id: 'think',
    title: 'The robot thinks',
    Icon: Settings02,
    text: 'It looks at every way the game could go from here (minimax) and picks the move that cannot lose. The best you can force against it is a draw.',
  },
  {
    id: 'move',
    title: 'The arm plays',
    Icon: Notification01,
    text: 'The Kinova Gen3 Lite picks up one of its O pieces from beside the board, places it on its square, and moves out of your way. Three in a row or a full board ends the game, and the score carries over to the next one.',
  },
] as const;

const FACTS = [
  { number: 9, label: 'squares' },
  { number: 8, label: 'ways to win' },
  { number: 255168, label: 'possible games, all solved' },
];

export function HowItWorks() {
  const [step, setStep] = useState<string>(STEPS[0].id);
  return (
    <section id="how" className="mx-auto mt-40 flex w-full max-w-[1000px] scroll-mt-28 flex-col items-center px-5">
      <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">
        <SplittingText
          type="words"
          text="How it works"
          inView
          inViewOnce
          initial={{ opacity: 0, y: 20, filter: 'blur(10px)' }}
          animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
          transition={{ duration: 0.6, ease: ease.out }}
          stagger={0.08}
        />
      </h2>
      <p className="mt-4 max-w-[36rem] text-center text-lg text-balance text-muted-foreground">
        Tic-tac-toe on a paper board. You and the robot take turns until someone gets three in a row.
      </p>

      <div className="mt-8 grid w-full grid-cols-3 gap-3">
        {FACTS.map((fact) => (
          <div key={fact.label} className="rounded-2xl border bg-card/40 p-4 text-center">
            <div className="text-3xl font-semibold tabular-nums md:text-4xl">
              <CountingNumber number={fact.number} inView inViewOnce thousandSeparator="," />
            </div>
            <div className="mt-1 text-xs text-muted-foreground md:text-sm">{fact.label}</div>
          </div>
        ))}
      </div>

      <Tabs value={step} onValueChange={setStep} className="mt-10 flex w-full flex-col items-center gap-6">
        <TabsHighlight className="absolute inset-0 z-0 rounded-lg bg-accent">
          <TabsList aria-label="Steps" className="flex flex-wrap items-center justify-center gap-1 text-sm">
            {STEPS.map(({ id, title }, i) => (
              <TabsHighlightItem key={id} value={id}>
                <TabsTrigger
                  value={id}
                  className="relative z-10 rounded-md px-3 py-1.5 text-muted-foreground transition-colors duration-300 hover:text-foreground data-[state=active]:text-foreground"
                >
                  <span className="mr-1.5 tabular-nums opacity-60">{i + 1}</span>
                  {title}
                </TabsTrigger>
              </TabsHighlightItem>
            ))}
          </TabsList>
        </TabsHighlight>

        <TabsContents className="w-full rounded-3xl border bg-card/40">
          {STEPS.map(({ id, title, Icon, text }) => (
            <TabsContent key={id} value={id} className="flex flex-col items-center gap-5 p-8 text-center md:p-12">
              <AnimateIcon animate loop loopDelay={900} animateOnHover>
                <span className="flex size-16 items-center justify-center rounded-2xl bg-accent">
                  <Icon size={30} />
                </span>
              </AnimateIcon>
              <h3 className="text-2xl font-medium">{title}</h3>
              <p className="max-w-[34rem] text-base text-balance text-muted-foreground">{text}</p>
            </TabsContent>
          ))}
        </TabsContents>
      </Tabs>

      <motion.p
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        className="mt-6 max-w-[34rem] text-center text-sm text-balance text-muted-foreground"
      >
        The robot only loses if a piece ends up somewhere it should not. If the arm drops a piece or the
        camera cannot read the board, the game stops and tells you what to fix.
      </motion.p>
    </section>
  );
}
