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

import { CodeRow, CodeSection, CodeStack, GRADIENT, Snippet } from '@/components/home/code-section';
import { primaryButton } from '@/components/play/styles';
import { ARM_MOVES, CAMERA_READS, GAME_LOGIC, ROBOT_DECIDES } from '@/lib/code-samples';

const rise = { fade: true, blur: true, slide: { direction: 'up', offset: 28 }, inView: true } as const;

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
      heading={{
        label: 'The game',
        title: 'Tic-tac-toe in',
        gradient: 'a few lines',
        intro: 'The whole game is plain Python with no robot in it: a board is nine characters, and the rules fit on a screen.',
      }}
    >
      <CodeRow
        eyebrow="game.py"
        notes={[
          {
            title: 'A board is a string',
            text: 'Nine characters, one per square, read row by row: a space for empty, X or O for a piece. Squares are numbered 1 to 9, so the string "X   O    " is an X in the top-left corner and an O in the middle.',
          },
          {
            title: 'Eight ways to win',
            text: 'Three rows, three columns and two diagonals, written once as LINES. winner() walks through them and returns X or O as soon as three matching squares line up, or nothing at all.',
          },
          {
            title: 'Every legal move',
            text: 'legal_moves() lists the empty squares. Both the robot and the web page use it to know what is allowed, so an occupied square can never be played.',
          },
          {
            title: 'Scored, then chosen',
            text: '_score() plays a position out to the end and returns +1, 0 or -1, and best_move() takes the square with the highest score. lru_cache remembers every position it has already worked out.',
          },
          {
            title: 'Tested without hardware',
            text: 'Because it is plain Python with no ROS in it, the same file runs in the unit tests, in a terminal and on the robot. The web demo uses a line-by-line TypeScript copy of it.',
          },
        ]}
      >
        <Snippet file="game.py" code={GAME_LOGIC} duration={7000} />
      </CodeRow>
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
    <section id="brain" className="mx-auto mt-36 flex w-full max-w-[1100px] scroll-mt-28 flex-col items-center px-5">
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
      heading={{
        label: 'The eyes',
        title: 'How the camera',
        gradient: 'reads the board',
        intro: 'Every square and every piece carries a printed marker. The camera finds them, and the board is whatever markers are hidden.',
      }}
    >
      <CodeStack
        eyebrow="markers.py"
        notes={[
          {
            title: 'Hidden marker, piece on it',
            text: 'Each square has its own marker. When a piece covers it, the piece carries a marker of its own on top, and its ID says whether it is an X or an O. read_board() puts that shape on the square it covers.',
          },
          {
            title: 'Covered is not empty',
            text: 'A hand or the arm hides a marker too. A square that is hidden but has no piece marker on it is marked "?" and is never read as empty, so the robot does not play onto a square it cannot see.',
          },
          {
            title: 'Wait until it is still',
            text: 'MarkerWatcher only accepts a move once the board has stayed the same for a moment, and exactly one new piece of yours is on it. Two at once, or a hand in the way, and it waits.',
          },
        ]}
      >
        <Snippet file="markers.py" code={CAMERA_READS} duration={8000} />
      </CodeStack>
    </CodeSection>
  );
}

export function RobotDecides() {
  return (
    <CodeSection
      id="robot"
      heading={{
        label: 'The arm',
        title: 'How the robot',
        gradient: 'decides and moves',
        intro: 'Choosing the square is one line. Getting a piece onto it, to the millimetre, is where the care goes.',
      }}
    >
      <CodeRow
        eyebrow="Deciding"
        notes={[
          {
            title: 'Check the camera first',
            text: 'Before the robot plans anything, the game compares its own record of the board with what the camera sees. If they disagree, the game stops and asks you to fix the board rather than play on a wrong one.',
          },
          {
            title: 'Ask minimax',
            text: 'best_move() from game.py returns the square. That is the only decision the robot makes: everything after it is about carrying out the move.',
          },
          {
            title: 'Pick, then place',
            text: 'The arm picks up one of its pieces and places it on the target. If either step fails, it moves clear and asks for help with a message that says which one went wrong.',
          },
        ]}
      >
        <Snippet file="game_manager.py" code={ROBOT_DECIDES} duration={6500} />
      </CodeRow>

      <CodeRow
        flip
        eyebrow="Moving"
        notes={[
          {
            title: 'Above, down, act, up',
            text: 'The arm travels above the target at a safe height, comes straight down in two steps, closes or opens the gripper, and goes back up the same way. Straight lines keep it clear of the other pieces.',
          },
          {
            title: 'Always lift clear',
            text: 'The lift happens even if the gripper step failed, so the arm is never left low over the board where it could knock a piece.',
          },
          {
            title: 'Never trust a move',
            text: 'The driver says "done" even when the arm aborts partway. So after every move the code reads the pose back and checks it is within a centimetre of where it was sent. A miss is treated as a failure.',
          },
        ]}
      >
        <Snippet file="arm.py" code={ARM_MOVES} duration={7500} />
      </CodeRow>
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

