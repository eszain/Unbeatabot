'use client';

import Link from 'next/link';

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';

const QUESTIONS = [
  {
    q: 'What do I need to play?',
    a: 'The lab setup: the Kinova Gen3 Lite on its table, the camera over the board, the paper board with its markers and the foam pieces. Your laptop connects to the robot through a small bridge program, and the Play page walks you through it.',
  },
  {
    q: 'Can I try it without the robot?',
    a: 'Yes. Choose demo mode on the Play page. It plays by the same rules against a pretend robot, so you can see the whole game, sounds included, with no hardware.',
  },
  {
    q: 'Who goes first, and which piece am I?',
    a: 'You are X and you go first. The robot is O. Your score, the robot’s score and draws carry over from game to game until you leave the page.',
  },
  {
    q: 'What if the robot drops a piece?',
    a: 'The arm moves clear and the game asks you for help: put the piece where it should be, then press Resume. The game carries on from there.',
  },
  {
    q: 'Is the robot calibrated?',
    a: 'The board and the arm are calibrated in the lab, and the game uses that saved calibration. If the board or the camera has moved, the Play page lets you start a recalibration before the game.',
  },
];

export function GoodToKnow() {
  return (
    <section id="faq" className="mx-auto mt-32 w-full max-w-[720px] scroll-mt-28 px-5">
      <h2 className="text-center text-3xl font-semibold tracking-tight md:text-4xl">Good to know</h2>
      <Accordion type="single" collapsible defaultValue="item-0" className="mt-8 rounded-2xl border bg-card/40 px-5">
        {QUESTIONS.map(({ q, a }, i) => (
          <AccordionItem key={q} value={`item-${i}`}>
            <AccordionTrigger className="py-4 text-base">{q}</AccordionTrigger>
            <AccordionContent className="text-muted-foreground">{a}</AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
      <p className="mt-6 text-center text-sm text-muted-foreground">
        More in the{' '}
        <a
          href="https://github.com/eszain/Unbeatabot"
          className="font-medium text-foreground underline underline-offset-4"
        >
          project README
        </a>
        , or just{' '}
        <Link href="/play" className="font-medium text-foreground underline underline-offset-4">
          play a game
        </Link>
        .
      </p>
    </section>
  );
}
