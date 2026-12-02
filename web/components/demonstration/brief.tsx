'use client';

import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { HugeiconsIcon } from '@hugeicons/react';
import Link from 'next/link';

import { Chapter, Part } from '@/components/demonstration/chapters';
import { REFERENCES } from '@/components/demonstration/discussion';
import { PILLARS } from '@/components/demonstration/introduction';
import { Architecture, NOTES } from '@/components/demonstration/method';
import { STATS, StatTile, TargetsTable } from '@/components/demonstration/results';
import { DemoBoard } from '@/components/home/demo-board';
import { rise, Stagger } from '@/components/site/reveal';
import { ArrowRight01 } from '@/registry/hugeicons/arrow-right-01';

/** The short version of the proposal-to-final table: four changes, one line each side. */
const CHANGES = [
  {
    aspect: 'Seeing your move',
    proposed: 'Type the square, later compare webcam pictures of the board.',
    built: 'Printed markers on every square and piece, read by one camera.',
  },
  {
    aspect: 'Moving the arm',
    proposed: 'ros2_kortex and MoveIt 2 to plan paths.',
    built: 'The course driver and straight moves, with the wrist angle worked out in closed form.',
  },
  {
    aspect: 'Finding the board',
    proposed: 'Touch three corners with the gripper.',
    built: 'The camera reads the board’s markers. Touching a few of them ties camera to arm.',
  },
  {
    aspect: 'Gripping the X',
    proposed: 'Close into the notches between its arms.',
    built: 'Close across the flat ends of two arms. In the lab the notches closed on nothing.',
  },
];

export function BriefIntroduction() {
  return (
    <Chapter
      index={0}
      summary="A Kinova Gen3 Lite arm plays tic-tac-toe on a real board against a person. It sees the board with a camera, chooses its move with minimax, and sets down a foam piece with its gripper."
    >
      <Part id="task" label="1.1 The task" title="See, decide, act">
        <Stagger holdDelay={110} className="grid gap-4 md:grid-cols-3">
          {PILLARS.map(({ icon, name, text }) => (
            <div key={name} className="flex h-full gap-4 rounded-2xl border bg-card/30 p-5">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent">
                <HugeiconsIcon icon={icon} size={20} strokeWidth={1.8} />
              </span>
              <div>
                <div className="font-medium">{name}</div>
                <p className="mt-1 text-[15px] leading-relaxed text-muted-foreground">{text}</p>
              </div>
            </div>
          ))}
        </Stagger>
      </Part>

      <Part id="changes" label="1.2 Proposal to final" title="What changed">
        <Stagger holdDelay={70} className="flex flex-col">
          {CHANGES.map((c) => (
            <div key={c.aspect} className="grid gap-2 border-t py-6 md:grid-cols-[11rem_minmax(0,1fr)_2.5rem_minmax(0,1fr)] md:gap-6">
              <div className="font-medium">{c.aspect}</div>
              <p className="leading-relaxed text-muted-foreground">{c.proposed}</p>
              <div className="hidden justify-center pt-1 text-muted-foreground md:flex">
                <ArrowRight01 size={20} animateOnView="default-loop" />
              </div>
              <p className="leading-relaxed">{c.built}</p>
            </div>
          ))}
        </Stagger>
      </Part>
    </Chapter>
  );
}

export function BriefMethod() {
  return (
    <Chapter index={1} summary="A few ROS 2 programs, a camera, the arm and a web page. The code and equations are on the detailed page.">
      <Part id="architecture" label="2.1 Architecture" title="How the parts talk">
        <Effect {...rise} zoom={{ initialScale: 0.97 }}>
          <Architecture />
        </Effect>
        <Stagger holdDelay={110} className="mt-8 grid gap-6 md:grid-cols-3">
          {NOTES.map((note) => (
            <div key={note.title} className="border-l-2 pl-4">
              <div className="font-medium">{note.title}</div>
              <p className="mt-1.5 text-[15px] leading-relaxed text-muted-foreground">{note.text}</p>
            </div>
          ))}
        </Stagger>
      </Part>
    </Chapter>
  );
}

// Of the measurements: games checked, markers read, where moves stopped, pieces put back.
const HEADLINE = [0, 4, 2, 6].map((i) => STATS[i]!);

export function BriefResults() {
  return (
    <Chapter index={2} summary="What the system does on the real table, and how it measures up against the targets in our proposal.">
      <Part id="demonstration" label="3.1 Demonstration" title="How it plays and how we measured it">
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
          <Effect {...rise} zoom={{ initialScale: 0.96 }}>
            <div className="rounded-3xl border bg-card/50 p-5 backdrop-blur">
              <DemoBoard className="mx-auto" />
            </div>
            <p className="mt-4 text-center text-sm text-muted-foreground">
              The same minimax the robot uses, against a careless X.{' '}
              <Link href="/play" className="font-medium text-foreground underline underline-offset-4">
                Try it
              </Link>
              .
            </p>
          </Effect>
          <Stagger holdDelay={70} className="grid gap-4 sm:grid-cols-2">
            {HEADLINE.map((stat) => (
              <StatTile key={stat.title} stat={stat} />
            ))}
          </Stagger>
        </div>
      </Part>

      <Part id="targets" label="3.2 Success" title="Against our targets">
        <TargetsTable />
      </Part>
    </Chapter>
  );
}

const LESSONS = [
  {
    label: 'What worked',
    items: [
      { title: 'Markers on everything', text: 'One camera gives the board, every piece, and where the board sits in the arm’s frame.' },
      { title: 'Never trusting the driver', text: 'Reading the pose back after every move caught moves that stopped short while reporting success.' },
      { title: 'A fake arm', text: 'It copies the real arm’s timing, so the game and the web app were built away from the lab.' },
    ],
  },
  {
    label: 'What didn’t',
    items: [
      { title: 'Gripping the X by its notches', text: 'The proposal’s grasp closed on nothing, so we grip across the flat ends instead.' },
      { title: 'Small markers on the X’s', text: 'At 720p they read about half the time, so some turns are slower.' },
      { title: 'A board that moved', text: 'Shifted 4.5 cm, the far squares left the arm’s reach until we moved it back.' },
    ],
  },
  {
    label: 'Next time',
    items: [
      { title: 'Log every trial', text: 'The success rates in our proposal would come straight from the data.' },
      { title: 'A sharper camera', text: '1080p, or bigger markers on the X’s.' },
      { title: 'One Linux machine', text: 'No video stream from Windows into WSL2.' },
    ],
  },
];

export function BriefDiscussion() {
  return (
    <Chapter index={3} summary="What we would keep, what fought us, and what we would change.">
      <div className="mx-auto mt-14 w-full max-w-[1200px] px-5">
        <Stagger holdDelay={110} className="grid gap-4 lg:grid-cols-3">
          {LESSONS.map((group) => (
            <div key={group.label} className="h-full rounded-3xl border bg-card/30 p-6">
              <div className="text-xs font-medium tracking-wide text-muted-foreground uppercase">{group.label}</div>
              <ul className="mt-5 flex flex-col gap-5">
                {group.items.map((item) => (
                  <li key={item.title}>
                    <div className="font-medium">{item.title}</div>
                    <p className="mt-1 text-[15px] leading-relaxed text-muted-foreground">{item.text}</p>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </Stagger>
      </div>
    </Chapter>
  );
}

// The first six entries are the ones the method rests on; the planned-but-unused tools are on the detailed page.
const KEY_REFERENCES = REFERENCES.slice(0, 6);

export function BriefReferences() {
  return (
    <Chapter index={4} summary="The tools, papers and documents this project stands on.">
      <div className="mx-auto mt-14 w-full max-w-[1200px] px-5">
        <Stagger holdDelay={50} className="grid gap-x-12 md:grid-cols-2">
          {KEY_REFERENCES.map((ref, i) => (
            <div key={ref.text} className="flex gap-4 border-t py-4">
              <span className="w-7 shrink-0 font-mono text-sm text-muted-foreground tabular-nums">[{i + 1}]</span>
              <div className="min-w-0 text-[15px] leading-relaxed">
                {ref.text}
                {ref.href && (
                  <a
                    href={ref.href}
                    target="_blank"
                    rel="noreferrer noopener"
                    className="mt-1 block font-mono text-xs break-all text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
                  >
                    {ref.href}
                  </a>
                )}
              </div>
            </div>
          ))}
        </Stagger>
        <p className="mt-10 border-t pt-6 text-muted-foreground">
          The long version, with the code, the equations and every change from the proposal, is on the{' '}
          <Link href="/demo-detailed" className="font-medium text-foreground underline underline-offset-4">
            detailed demonstration
          </Link>
          .
        </p>
      </div>
    </Chapter>
  );
}
