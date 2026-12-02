'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { Highlight } from '@animate-ui/react/primitives/effects/highlight';
import { Magnetic } from '@animate-ui/react/primitives/effects/magnetic';
import { Shine } from '@animate-ui/react/primitives/effects/shine';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
import { MotionGrid, MotionGridCells, type Frames } from '@animate-ui/react/primitives/motion-grid';
import { CountingNumber } from '@animate-ui/react/primitives/texts/counting-number';
import { GradientText } from '@animate-ui/react/primitives/texts/gradient';
import { CubeIcon, Grid3X3Icon, RoboticIcon, WebcamIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { motion } from 'motion/react';
import Link from 'next/link';

import { CHAPTERS } from '@/components/demonstration/chapters';
import { primaryButton } from '@/components/play/styles';
import { rise, Stagger } from '@/components/site/reveal';
import { GRADIENT } from '@/lib/shared';

function Heading({ label, title, gradient }: { label: string; title: string; gradient: string }) {
  return (
    <>
      <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
        {label}
      </span>
      <h2 className="mt-5 text-4xl font-semibold tracking-tight text-balance md:text-6xl">
        {title} <GradientText text={gradient} gradient={GRADIENT} />
      </h2>
    </>
  );
}

const SETUP = [
  {
    icon: RoboticIcon,
    name: 'Kinova Gen3 Lite',
    text: 'A six-joint arm with a two-finger gripper. It points straight down to pick a piece up and to set it down.',
  },
  {
    icon: WebcamIcon,
    name: 'A webcam on a tripod',
    text: 'A LifeCam Studio on the far side of the board from the arm, reading the markers at 1280 × 720.',
  },
  {
    icon: Grid3X3Icon,
    name: 'A paper board',
    text: 'A 33.5 cm square sheet with nine 11 cm squares, and a printed marker in the middle of each one.',
  },
  {
    icon: CubeIcon,
    name: 'Foam pieces',
    text: 'X’s for you and O’s for the robot, each with its own marker on top. The robot takes its O’s from beside the board.',
  },
];

export function TheSetup() {
  return (
    <section id="setup" className="mx-auto mt-36 flex w-full max-w-[1200px] scroll-mt-28 flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <Heading label="The setup" title="What is on" gradient="the table" />
        <p className="mx-auto mt-5 max-w-[40rem] text-lg text-balance text-muted-foreground">
          Everything the robot needs fits on one lab table, and nothing on it is measured by hand.
        </p>
      </Stagger>
      {/* Highlight adds no wrapper of its own, so the grid goes on the Effect around it. */}
      <Effect {...rise} className="mt-12 grid w-full gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Highlight hover className="inset-0 rounded-3xl bg-accent/60" itemsClassName="h-full">
          {SETUP.map(({ icon, name, text }) => (
            <div key={name} className="flex h-full flex-col gap-4 rounded-3xl border bg-card/30 p-6">
              <span className="flex size-11 items-center justify-center rounded-xl bg-background">
                <HugeiconsIcon icon={icon} size={22} strokeWidth={1.8} />
              </span>
              <div className="text-lg font-medium">{name}</div>
              <p className="text-[15px] leading-relaxed text-muted-foreground">{text}</p>
            </div>
          ))}
        </Highlight>
      </Effect>
    </section>
  );
}

// The grid scans the squares one by one, then settles on the move it chose.
const THINKING: Frames = [
  ...[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => [[i % 3, Math.floor(i / 3)]] as Frames[number]),
  [[1, 1]],
  [[1, 1]],
  [[1, 1]],
  [],
];

export function TheBrain() {
  return (
    <section id="brain" className="mx-auto mt-36 flex w-full max-w-[1100px] scroll-mt-28 flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <Heading label="The brain" title="Every move," gradient="thought through" />
        <p className="mx-auto mt-5 max-w-[40rem] text-lg text-balance text-muted-foreground">
          The robot does not guess and it does not learn from you. It works out the whole game.
        </p>
      </Stagger>
      <div className="mt-12 grid w-full items-center gap-10 md:grid-cols-2">
        <Stagger holdDelay={110} className="flex flex-col gap-5 text-base leading-relaxed text-muted-foreground">
          <p>
            It uses an algorithm called <span className="font-medium text-foreground">minimax</span>. For its turn it
            looks at every square it could take, then at every reply you could make, then its reply to that, all the way
            to the end of the game. A win for it scores high, a loss scores low.
          </p>
          <p>
            Then it takes the square that leads to the best result even if you play your best. Faster wins score higher,
            so it finishes you off quickly when it can.
          </p>
          <p>
            With only 255,168 possible games this takes no time at all, and it means the robot plays tic-tac-toe
            perfectly: it can win, or draw, but it can never lose by its own mistake.
          </p>
        </Stagger>

        <Effect {...rise} zoom={{ initialScale: 0.92 }} className="flex justify-center">
          <Tilt maxTilt={10}>
            <TiltContent className="rounded-3xl border bg-card/60 p-8 backdrop-blur">
              <MotionGrid gridSize={[3, 3]} frames={THINKING} duration={260} className="gap-3">
                <MotionGridCells className="size-14 rounded-xl bg-accent transition-colors duration-300 data-[active=true]:bg-sky-500 md:size-16" />
              </MotionGrid>
              <p className="mt-6 text-center text-sm text-muted-foreground">Looking at every square, then choosing.</p>
            </TiltContent>
          </Tilt>
        </Effect>
      </div>
    </section>
  );
}

const TURN = [
  { who: 'you', title: 'You place an X', text: 'Put your piece on any free square, then take your hand away.' },
  {
    who: 'markers.py',
    title: 'The camera sees it',
    text: 'Once exactly one new X has stayed still for 1.5 seconds, the move counts. A hand over the board only hides squares, so it never counts as a move.',
  },
  {
    who: 'game.py',
    title: 'Minimax answers',
    text: 'The game checks that the camera agrees with its own record, then works out the best square.',
  },
  {
    who: 'arm.py',
    title: 'The arm places an O',
    text: 'It picks up one of its pieces from beside the board, sets it on that square, moves out of the camera’s way and checks the piece is there.',
  },
];

export function OneTurn() {
  return (
    <section id="turn" className="mx-auto mt-36 flex w-full max-w-[1200px] scroll-mt-28 flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <Heading label="One turn" title="From your X" gradient="to its O" />
        <p className="mx-auto mt-5 max-w-[40rem] text-lg text-balance text-muted-foreground">
          The same four steps, every time you play, until someone has three in a row or the board is full.
        </p>
      </Stagger>
      <div className="relative mt-14 w-full">
        {/* The line the steps hang on draws itself across, then each step rises in. */}
        <motion.div
          aria-hidden="true"
          className="absolute top-5 right-[12.5%] left-[12.5%] hidden h-px origin-left bg-border lg:block"
          initial={{ scaleX: 0 }}
          whileInView={{ scaleX: 1 }}
          viewport={{ once: true, margin: '-80px' }}
          transition={{ duration: 1.2, ease: 'easeInOut' }}
        />
        <Stagger holdDelay={160} className="grid gap-10 lg:grid-cols-4 lg:gap-6">
          {TURN.map((step, i) => (
            <div key={step.title} className="relative flex flex-col items-center text-center">
              <span className="z-10 flex size-10 items-center justify-center rounded-full border bg-background font-mono text-sm tabular-nums">
                {i + 1}
              </span>
              <span className="mt-5 rounded-md bg-accent px-2 py-0.5 font-mono text-xs text-muted-foreground">{step.who}</span>
              <div className="mt-3 text-lg font-medium">{step.title}</div>
              <p className="mt-2 max-w-[18rem] text-[15px] leading-relaxed text-muted-foreground">{step.text}</p>
            </div>
          ))}
        </Stagger>
      </div>
    </section>
  );
}

const NUMBERS = [
  { value: 642, decimals: 0, unit: '', label: 'complete games checked against every possible reply. The robot lost none.' },
  { value: 0.035, decimals: 3, unit: '°', label: 'largest error of our wrist model against the arm’s own inverse kinematics.' },
  { value: 201, decimals: 0, unit: '', label: 'automated tests passing, before any of them touch ROS or the arm.' },
];

export function TheProject() {
  return (
    <section id="project" className="mx-auto mt-36 flex w-full max-w-[1200px] scroll-mt-28 flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <Heading label="The project" title="Built, tested and" gradient="measured" />
        <p className="mx-auto mt-5 max-w-[42rem] text-lg text-balance text-muted-foreground">
          Unbeatabot is our robotics project for EECS 4421. The demonstration goes through it the way a report would: what
          we set out to do, how it works, what we measured on the real arm, and what we learned.
        </p>
      </Stagger>
      <Stagger holdDelay={120} className="mt-12 grid w-full gap-4 md:grid-cols-3">
        {NUMBERS.map(({ value, decimals, unit, label }) => (
          <div key={label} className="flex h-full flex-col gap-2 rounded-3xl border bg-card/40 p-6 backdrop-blur">
            <div className="text-5xl font-semibold tracking-tight tabular-nums">
              <CountingNumber number={value} decimalPlaces={decimals} inView inViewOnce />
              {unit}
            </div>
            <p className="text-[15px] leading-relaxed text-muted-foreground">{label}</p>
          </div>
        ))}
      </Stagger>
      <Effect {...rise} className="mt-10 flex flex-col items-center gap-8">
        <nav aria-label="Demonstration chapters" className="flex flex-wrap justify-center gap-1">
          <Highlight hover className="inset-0 rounded-full bg-accent">
            {CHAPTERS.map((chapter, i) => (
              <Link
                key={chapter.id}
                href={`/demonstration#${chapter.id}`}
                className="flex items-center gap-2 rounded-full px-4 py-2 text-sm text-muted-foreground transition-colors hover:text-foreground"
              >
                <span className="font-mono text-xs opacity-60">0{i + 1}</span>
                {chapter.title}
              </Link>
            ))}
          </Highlight>
        </nav>
        <Magnetic strength={0.3} range={160}>
          <Shine loop loopDelay={1800} opacity={0.25} className="overflow-hidden rounded-lg">
            <Button asChild className={cn(primaryButton, 'h-12 px-8 text-base')}>
              <Link href="/demonstration">Open the demonstration</Link>
            </Button>
          </Shine>
        </Magnetic>
      </Effect>
    </section>
  );
}

export function FinalCta({ className }: { className?: string }) {
  return (
    <section className={cn('mx-auto mt-36 flex w-full max-w-[800px] flex-col items-center px-5 text-center', className)}>
      <Stagger holdDelay={100} className="flex flex-col items-center">
        <h2 className="text-4xl font-semibold tracking-tight text-balance md:text-6xl">
          Think you can <GradientText text="beat it?" gradient={GRADIENT} />
        </h2>
        <p className="mx-auto mt-5 max-w-[32rem] text-lg text-balance text-muted-foreground">
          Start a game now. No robot needed: demo mode plays by the same rules.
        </p>
        <div className="mt-8">
          <Magnetic strength={0.3} range={160}>
            <Shine loop loopDelay={1800} opacity={0.25} className="overflow-hidden rounded-lg">
              <Button asChild className={cn(primaryButton, 'h-12 px-8 text-base')}>
                <Link href="/play">Play now</Link>
              </Button>
            </Shine>
          </Magnetic>
        </div>
      </Stagger>
    </section>
  );
}
