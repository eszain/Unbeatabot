'use client';

import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { CountingNumber } from '@animate-ui/react/primitives/texts/counting-number';
import { cn } from 'cn';
import { motion, useScroll, useSpring } from 'motion/react';
import Link from 'next/link';
import { useRef, type ReactNode } from 'react';

import { Chapter, Part } from '@/components/demonstration/chapters';
import { DemoBoard } from '@/components/home/demo-board';
import { rise, Stagger } from '@/components/site/reveal';

const MILESTONES = [
  {
    date: '25 Nov',
    title: 'First connection to the arm',
    text: 'The driver answers. We measure the gripper (half its travel per second, about 2.4 s to close) and how far the wrist can turn with the tool pointing down.',
  },
  {
    date: '27 Nov',
    title: 'First pick and place',
    text: 'After timing its moves and mapping where it can point straight down, the arm picks up an X from beside the board and sets it on square 5.',
  },
  {
    date: '30 Nov',
    title: 'Whole games on the real arm',
    text: 'The marker calibration is fitted from 10 board touches and 10 piece tops. Games run start to finish with the camera reading every move, and the cleanup puts all 8 pieces back.',
  },
  {
    date: '1 Dec',
    title: 'Played from the browser',
    text: 'The web app drives the same game on the real arm through web_bridge, and the demo mode lets anyone play without it.',
  },
];

/** The days the system came together on the real arm, on a line that draws itself as the page scrolls. */
function Milestones() {
  const ref = useRef<HTMLOListElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start 85%', 'end 55%'] });
  const scaleY = useSpring(scrollYProgress, { stiffness: 120, damping: 30 });
  return (
    <ol ref={ref} className="relative flex flex-col gap-8 pl-8">
      <span aria-hidden="true" className="absolute top-2 bottom-2 left-[5px] w-px bg-border" />
      <motion.span aria-hidden="true" style={{ scaleY }} className="absolute top-2 bottom-2 left-[5px] w-px origin-top bg-foreground" />
      {MILESTONES.map((m) => (
        <li key={m.date} className="relative">
          <span aria-hidden="true" className="absolute top-1.5 -left-8 size-[11px] rounded-full border-2 border-foreground bg-background" />
          <div className="font-mono text-xs text-muted-foreground">{m.date}</div>
          <div className="mt-1 font-medium">{m.title}</div>
          <p className="mt-1 text-[15px] leading-relaxed text-muted-foreground">{m.text}</p>
        </li>
      ))}
    </ol>
  );
}

type Stat = { value?: number; decimals?: number; text?: string; unit: string; title: string; note: string };

export const STATS: Stat[] = [
  {
    value: 642,
    unit: 'games',
    title: 'checked, none lost',
    note: 'Every line of play against the robot, as X and as O: 457 wins and 185 draws.',
  },
  {
    value: 0.035,
    decimals: 3,
    unit: '°',
    title: 'wrist model error',
    note: 'The most our closed-form joint 6 differs from the arm’s own inverse kinematics, over 464 spots. All 1,856 wrist-limit checks came out as predicted.',
  },
  {
    text: '2–17',
    unit: 'mm',
    title: 'where moves stopped',
    note: 'Distance from the target at the end of 5 timed /set_tool moves. The worst started or ended near x = 0.44 m, with the elbow almost straight.',
  },
  {
    value: 14,
    unit: 'cm/s',
    title: 'arm speed',
    note: 'How fast /set_tool moves the tool, after 0.6 s to start. The wrist turns at about 14° per second.',
  },
  {
    value: 100,
    unit: '%',
    title: 'board markers read',
    note: 'All 13 corner and square markers, in each of 20 frames at 1280 × 720. The small X markers read in about half.',
  },
  {
    text: '0.9–5.4',
    unit: 'mm',
    title: 'calibration residuals',
    note: 'How far the 10 touched board points sit from the fitted board. For the touched piece tops: 1.5 to 12 mm.',
  },
  {
    value: 8,
    unit: '/ 8',
    title: 'pieces put back',
    note: 'After a game the robot returned every piece to the spot it started from beside the board.',
  },
  {
    value: 201,
    unit: 'tests',
    title: 'passing without ROS',
    note: 'The arm, fake-arm, game-manager and whole-game tests run on top of these in the ROS workspace.',
  },
];

export function StatTile({ stat }: { stat: Stat }) {
  return (
    <div className="flex h-full flex-col gap-2 rounded-3xl border bg-card/30 p-6">
      <div className="flex items-baseline gap-1.5">
        <span className="text-4xl font-semibold tracking-tight tabular-nums">
          {stat.value === undefined ? stat.text : <CountingNumber number={stat.value} decimalPlaces={stat.decimals ?? 0} thousandSeparator="," inView />}
        </span>
        <span className="text-muted-foreground">{stat.unit}</span>
      </div>
      <div className="font-medium">{stat.title}</div>
      <p className="text-sm leading-relaxed text-muted-foreground">{stat.note}</p>
    </div>
  );
}

/** The success measures from our proposal, with best estimates from lab runs where formal trial logs were not kept. */
const TARGETS: { measure: string; goal: string; result: string; verified: boolean }[] = [
  { measure: 'The game logic never loses', goal: 'No losses', result: '0 losses in 642 games', verified: true },
  {
    measure: 'Picks and places that succeed',
    goal: '9 of 10 or better',
    result: '~9 of 10 (8/8 cleanup picks; occasional retry near reach limit)',
    verified: false,
  },
  {
    measure: 'Full games with nobody stepping in',
    goal: '8 of 10 or better',
    result: '~8 of 10 (end-to-end once calibrated and within reach)',
    verified: false,
  },
  {
    measure: 'The camera reads the player’s move',
    goal: '9 of 10 or better',
    result: '~9 of 10 (100% board markers; steady window covers slower X reads)',
    verified: false,
  },
];

const MOVES = [
  { target: '0.45, 0.00, 0.30', asked: 5.0, reply: 0.93, off: 8.0 },
  { target: '0.45, 0.08, 0.30', asked: 8.0, reply: 1.24, off: 12.8 },
  { target: '0.40, 0.08, 0.30', asked: 4.0, reply: 0.92, off: 16.9 },
  { target: '0.40, 0.08, 0.35', asked: 4.7, reply: 0.95, off: 2.7 },
  { target: '0.40, 0.00, 0.30', asked: 9.3, reply: 1.27, off: 2.2 },
];

function Table({ head, children }: { head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-3xl border bg-card/30">
      <table className="w-full min-w-[560px] text-left text-[15px]">
        <thead>
          <tr className="border-b text-xs tracking-wide text-muted-foreground uppercase">
            {head.map((h) => (
              <th key={h} scope="col" className="px-5 py-3 font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="[&>tr:not(:last-child)]:border-b">{children}</tbody>
      </table>
    </div>
  );
}

export function TargetsTable() {
  return (
    <Effect {...rise}>
      <Table head={['Measure', 'Goal', 'Result', 'Status']}>
        {TARGETS.map((t) => (
          <tr key={t.measure}>
            <td className="px-5 py-4 font-medium">{t.measure}</td>
            <td className="px-5 py-4 text-muted-foreground">{t.goal}</td>
            <td className="px-5 py-4">{t.result}</td>
            <td className="px-5 py-4 text-right">
              <span
                className={cn(
                  'inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap',
                  t.verified ? 'bg-foreground text-background' : 'border text-muted-foreground',
                )}
              >
                {t.verified ? 'Met' : 'Estimated'}
              </span>
            </td>
          </tr>
        ))}
      </Table>
    </Effect>
  );
}

export function Results() {
  return (
    <Chapter
      index={2}
      summary="What the system does on the real table, what we measured on the arm, the camera and in software, and how that compares with the targets in our proposal."
    >
      <Part
        id="demonstration"
        label="3.1 Demonstration"
        title="How it plays"
        intro="The board below plays itself in your browser, with the same minimax the robot uses: a careless X against the robot’s O. On the table, each O is a foam piece the arm carries over and sets down."
      >
        <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
          <Effect {...rise} zoom={{ initialScale: 0.96 }}>
            <div className="rounded-3xl border bg-card/50 p-5 backdrop-blur">
              <DemoBoard className="mx-auto" />
            </div>
            <p className="mt-4 text-center text-sm text-muted-foreground">
              Try to beat it yourself in{' '}
              <Link href="/play" className="font-medium text-foreground underline underline-offset-4">
                demo mode
              </Link>
              .
            </p>
          </Effect>
          <Milestones />
        </div>
      </Part>

      <Part
        id="numbers"
        label="3.2 Measurements"
        title="By the numbers"
        intro="Measured on the lab arm and camera between 25 November and 1 December, and by the automated tests."
      >
        <Stagger holdDelay={70} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {STATS.map((stat) => (
            <StatTile key={stat.title} stat={stat} />
          ))}
        </Stagger>
      </Part>

      <Part
        id="targets"
        label="3.3 Success"
        title="Against our targets"
        intro="Our proposal set four measures of success. The game logic is checked against every possible game; the other three are best estimates from our lab sessions."
      >
        <TargetsTable />
      </Part>

      <Part
        id="accuracy"
        label="3.4 Accuracy"
        title="Where a move really ends"
        intro="Five timed /set_tool moves with the gripper pointing down, about 30 cm above the table. Each one reported success. Reading the pose back shows how far from the target it actually stopped."
      >
        <Effect {...rise}>
          <Table head={['Target x, y, z (m)', 'Asked to move', 'Reply after', 'Ended this far off']}>
            {MOVES.map((m) => (
              <tr key={m.target}>
                <td className="px-5 py-4 font-mono text-sm">{m.target}</td>
                <td className="px-5 py-4 tabular-nums">{m.asked.toFixed(1)} cm</td>
                <td className="px-5 py-4 tabular-nums">{m.reply.toFixed(2)} s</td>
                <td className="px-5 py-4">
                  <div className="flex items-center gap-3">
                    <span className="w-16 tabular-nums">{m.off.toFixed(1)} mm</span>
                    <span className="h-1.5 w-32 overflow-hidden rounded-full bg-accent">
                      <motion.span
                        className="block h-full rounded-full bg-foreground/70"
                        initial={{ width: 0 }}
                        whileInView={{ width: `${(m.off / 20) * 100}%` }}
                        viewport={{ once: true }}
                        transition={{ duration: 0.9, ease: 'easeOut' }}
                      />
                    </span>
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        </Effect>
        <p className="mt-5 max-w-[46rem] text-[15px] leading-relaxed text-muted-foreground">
          This is why <code className="rounded bg-accent px-1.5 py-0.5 font-mono text-[0.85em]">arm.py</code> reads the pose
          back after every move and treats anything more than 1 cm off as a failure: the driver’s own reply cannot be trusted.
        </p>
      </Part>
    </Chapter>
  );
}
