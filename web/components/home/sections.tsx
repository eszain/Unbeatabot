'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Effect, Effects } from '@animate-ui/react/primitives/effects/effect';
import { Magnetic } from '@animate-ui/react/primitives/effects/magnetic';
import { Shine } from '@animate-ui/react/primitives/effects/shine';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
import { MotionGrid, MotionGridCells, type Frames } from '@animate-ui/react/primitives/motion-grid';
import { GradientText } from '@animate-ui/react/primitives/texts/gradient';
import { cn } from 'cn';
import Link from 'next/link';
import type { ReactElement } from 'react';

import { CodeSection, Snippet } from '@/components/home/code-section';
import { primaryButton } from '@/components/play/styles';
import { ARM_MOVES, CAMERA_READS, GAME_LOGIC, ROBOT_DECIDES } from '@/lib/code-samples';

const rise = { fade: true, blur: true, slide: { direction: 'up', offset: 28 }, inView: true } as const;

/** Black and white: the text shimmers between the muted and the full foreground colour. */
const GRADIENT = 'linear-gradient(90deg, var(--muted-foreground) 0%, var(--foreground) 50%, var(--muted-foreground) 100%)';

/** A container whose children fade, blur and slide in one after another as it scrolls into view. */
function Stagger({
  holdDelay,
  className,
  children,
}: {
  holdDelay: number;
  className?: string;
  children: ReactElement | ReactElement[];
}) {
  return (
    <div className={cn('[&>*]:w-full', className)}>
      <Effects holdDelay={holdDelay} {...rise}>
        {children}
      </Effects>
    </div>
  );
}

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

export function GameLogic() {
  return (
    <CodeSection
      id="game"
      label="The game"
      title={
        <>
          Tic-tac-toe in <GradientText text="a few lines" gradient={GRADIENT} />
        </>
      }
      intro="The whole game is plain Python with no robot in it: a board is nine characters, and the rules fit on a screen."
      notes={[
        { title: 'A board is a string', text: 'Nine characters, one per square, row by row. Squares are numbered 1 to 9.' },
        { title: 'Eight ways to win', text: 'Three rows, three columns and two diagonals. winner() checks each of them.' },
        { title: 'Tested without hardware', text: 'Because it is plain Python, the same code runs in the unit tests, in the web demo and on the robot.' },
      ]}
    >
      <Snippet file="game.py" code={GAME_LOGIC} duration={7000} />
    </CodeSection>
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
    <section className="mx-auto mt-36 flex w-full max-w-[1100px] flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <Heading label="The brain" title="Every move," gradient="thought through" />
        <p className="mt-5 max-w-[40rem] text-lg text-balance text-muted-foreground">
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

export function CameraReads() {
  return (
    <CodeSection
      id="camera"
      flip
      label="The eyes"
      title={
        <>
          How the camera <GradientText text="reads the board" gradient={GRADIENT} />
        </>
      }
      intro="Every square and every piece carries a printed marker. The camera finds them, and the board is whatever markers are hidden."
      notes={[
        { title: 'Hidden marker, piece on it', text: 'A square whose marker is covered, with a piece marker on top, holds that piece: an X or an O.' },
        { title: 'Covered is not empty', text: 'A hand or the arm hides a marker too, so an unexplained hidden square is marked "?" and never read as empty.' },
        { title: 'Wait until it is still', text: 'A move only counts once the board has stayed the same for a moment, and exactly one new piece of yours is on it.' },
      ]}
    >
      <Snippet file="markers.py" code={CAMERA_READS} duration={8000} />
    </CodeSection>
  );
}

export function RobotDecides() {
  return (
    <CodeSection
      id="robot"
      label="The arm"
      title={
        <>
          How the robot <GradientText text="decides and moves" gradient={GRADIENT} />
        </>
      }
      intro="Choosing the square is one line. Getting a piece onto it, to the millimetre, is where the care goes."
      notes={[
        { title: 'Decide', text: 'The game manager asks minimax for the best square, then hands the arm a piece and that square.' },
        { title: 'Down, act, up', text: 'The arm travels above the target, comes straight down, closes or opens the gripper, and lifts clear.' },
        { title: 'Never trust a move', text: 'The driver says "done" even when the arm aborts, so every move reads the pose back and compares it. A miss asks you for help.' },
      ]}
    >
      <Snippet file="game_manager.py" code={ROBOT_DECIDES} duration={6500} />
      <Snippet file="arm.py" code={ARM_MOVES} duration={7500} />
    </CodeSection>
  );
}

export function FinalCta({ className }: { className?: string }) {
  return (
    <section className={cn('mx-auto mt-36 flex w-full max-w-[800px] flex-col items-center px-5 text-center', className)}>
      <Stagger holdDelay={100} className="flex flex-col items-center">
        <h2 className="text-4xl font-semibold tracking-tight text-balance md:text-6xl">
          Think you can <GradientText text="beat it?" gradient={GRADIENT} />
        </h2>
        <p className="mt-5 max-w-[32rem] text-lg text-balance text-muted-foreground">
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

