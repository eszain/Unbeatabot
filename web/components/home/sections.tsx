'use client';

import { AnimateIcon } from '@animate-ui/react/icons';
import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Effect, Effects } from '@animate-ui/react/primitives/effects/effect';
import { Magnetic } from '@animate-ui/react/primitives/effects/magnetic';
import { Shine } from '@animate-ui/react/primitives/effects/shine';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
import { MotionGrid, MotionGridCells, type Frames } from '@animate-ui/react/primitives/motion-grid';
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
import { GradientText } from '@animate-ui/react/primitives/texts/gradient';
import { HighlightText } from '@animate-ui/react/primitives/texts/highlight';
import { cn } from 'cn';
import Link from 'next/link';
import { useState, type ReactElement, type ReactNode } from 'react';

import { primaryButton } from '@/components/play/styles';
import { CheckmarkCircle02 } from '@/registry/hugeicons/checkmark-circle-02';
import { Clapperboard } from '@/registry/hugeicons/clapperboard';
import { Notification01 } from '@/registry/hugeicons/notification-01';
import { Sent } from '@/registry/hugeicons/sent';
import { Settings02 } from '@/registry/hugeicons/settings-02';
import { Sparkles } from '@/registry/hugeicons/sparkles';

type Icon = typeof Sent;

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

/** A titled section: a small label, a gradient headline and an intro, then the content. */
function Section({
  id,
  label,
  title,
  gradient,
  intro,
  children,
}: {
  id?: string;
  label: string;
  title: string;
  /** the part of the title shown with the moving gradient */
  gradient: string;
  intro: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="mx-auto mt-36 flex w-full max-w-[1100px] scroll-mt-28 flex-col items-center px-5">
      <Stagger holdDelay={90} className="flex flex-col items-center text-center">
        <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
          {label}
        </span>
        <h2 className="mt-5 text-4xl font-semibold tracking-tight text-balance md:text-6xl">
          {title} <GradientText text={gradient} />
        </h2>
        <p className="mt-5 max-w-[40rem] text-lg text-balance text-muted-foreground">{intro}</p>
      </Stagger>
      <div className="mt-12 w-full">{children}</div>
    </section>
  );
}

/** A card that tilts towards the pointer and catches a sweep of light. */
function FeatureCard({ Icon, title, children }: { Icon: Icon; title: string; children: ReactNode }) {
  return (
    <Tilt maxTilt={8} className="h-full">
      <TiltContent className="h-full">
        <Shine enableOnHover asChild opacity={0.12}>
          <div className="relative flex h-full flex-col gap-4 overflow-hidden rounded-3xl border bg-card/50 p-6">
            <AnimateIcon animateOnHover>
              <span className="flex size-12 items-center justify-center rounded-2xl bg-accent">
                <Icon size={24} />
              </span>
            </AnimateIcon>
            <h3 className="text-xl font-medium">{title}</h3>
            <p className="text-sm leading-relaxed text-muted-foreground">{children}</p>
          </div>
        </Shine>
      </TiltContent>
    </Tilt>
  );
}

const FACTS = [
  { number: 9, label: 'squares' },
  { number: 8, label: 'ways to win' },
  { number: 255168, label: 'possible games, all solved' },
];

export function Overview() {
  return (
    <Section
      id="how"
      label="The project"
      title="A tic-tac-toe opponent that"
      gradient="thinks, sees and moves"
      intro={
        <>
          Unbeatabot is a real robot arm that plays tic-tac-toe against you on a paper board. A camera watches the
          table, a program decides the best reply, and the arm picks up its own piece and places it. It was built for
          EECS 4421, Intelligent Robotics, and it is built so that the best you can ever get is{' '}
          <HighlightText text="a draw" className="rounded px-1 text-foreground" inView />.
        </>
      }
    >
      <div className="grid grid-cols-3 gap-3 md:gap-5">
        {FACTS.map((fact) => (
          <Effect key={fact.label} {...rise} zoom={{ initialScale: 0.9 }}>
            <div className="rounded-3xl border bg-card/40 p-4 text-center md:p-7">
              <div className="text-3xl font-semibold tabular-nums md:text-6xl">
                <CountingNumber number={fact.number} inView inViewOnce thousandSeparator="," />
              </div>
              <div className="mt-1.5 text-xs text-muted-foreground md:text-base">{fact.label}</div>
            </div>
          </Effect>
        ))}
      </div>
      <Effect {...rise}>
        <p className="mx-auto mt-10 max-w-[44rem] text-center text-base leading-relaxed text-balance text-muted-foreground">
          Everything on this page runs the same game you would play in the lab. You can try it right here in demo mode,
          or connect to the real arm if you are in the room with it.
        </p>
      </Effect>
    </Section>
  );
}

export function TheGame() {
  return (
    <Section
      label="The game"
      title="Simple rules,"
      gradient="a patient opponent"
      intro="It is the tic-tac-toe you know, played on a real board with real pieces. Here is how a game goes."
    >
      <Stagger holdDelay={120} className="grid gap-5 md:grid-cols-3">
        <FeatureCard Icon={Sent} title="You are X, and you go first">
          Put one of your foam pieces on any empty square of the paper board, then take your hand away. On this site you
          can also just click the square you want.
        </FeatureCard>
        <FeatureCard Icon={Settings02} title="The robot is O">
          After each of your moves the robot chooses a square and the arm places one of its own pieces there. It keeps
          its pieces beside the board and takes the next one each turn.
        </FeatureCard>
        <FeatureCard Icon={CheckmarkCircle02} title="Three in a row wins">
          A row, a column or a diagonal ends the game, and so does a full board. The score carries over, so you can
          keep playing and see whether you ever get past a draw.
        </FeatureCard>
      </Stagger>
    </Section>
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
    <Section
      label="The brain"
      title="Every move,"
      gradient="thought through"
      intro="The robot does not guess and it does not learn from you. It works out the whole game."
    >
      <div className="grid items-center gap-10 md:grid-cols-2">
        <Stagger holdDelay={110} className="flex flex-col gap-5 text-base leading-relaxed text-muted-foreground">
          <p>
            It uses an algorithm called <span className="font-medium text-foreground">minimax</span>. For its turn it
            looks at every square it could take, then at every reply you could make, then its reply to that, all the
            way to the end of the game. A win for it scores high, a loss scores low.
          </p>
          <p>
            Then it takes the square that leads to the best result even if you play your best. Faster wins score
            higher, so it finishes you off quickly when it can.
          </p>
          <p>
            With only 255,168 possible games this takes no time at all, and it means the robot plays tic-tac-toe
            perfectly: it can win, or draw, but it can never lose by its own mistake.
          </p>
        </Stagger>

        <Effect {...rise} zoom={{ initialScale: 0.92 }} className="flex justify-center">
          <Tilt maxTilt={10}>
            <TiltContent className="rounded-3xl border bg-card/50 p-8">
              <MotionGrid gridSize={[3, 3]} frames={THINKING} duration={260} className="gap-3">
                <MotionGridCells className="size-14 rounded-xl bg-accent transition-colors duration-300 data-[active=true]:bg-sky-500 md:size-16" />
              </MotionGrid>
              <p className="mt-6 text-center text-sm text-muted-foreground">Looking at every square, then choosing.</p>
            </TiltContent>
          </Tilt>
        </Effect>
      </div>
    </Section>
  );
}

const MARKERS = [
  { name: 'Corner markers', text: 'Four, outside the board. They show the camera where the board is.' },
  { name: 'Square markers', text: 'One in each square. A hidden marker means a piece is on that square.' },
  { name: 'X markers', text: 'On top of each X piece, so the camera knows it is yours.' },
  { name: 'O markers', text: 'On top of each O piece, so it can tell the robot’s pieces from yours.' },
];

export function TheEyes() {
  return (
    <Section
      label="The eyes"
      title="A camera that"
      gradient="reads the board"
      intro="Nothing is typed in. The robot sees your move the way you do, by looking at the table."
    >
      <div className="grid gap-10 md:grid-cols-[1.1fr_1fr]">
        <Stagger holdDelay={110} className="flex flex-col gap-5 text-base leading-relaxed text-muted-foreground">
          <p>
            A webcam above the table looks at the paper board. Every square and every piece carries a printed{' '}
            <span className="font-medium text-foreground">ArUco marker</span>: a small black and white square pattern
            that a computer can find and read easily, even at an angle.
          </p>
          <p>
            When your piece covers a square’s marker, and the board has stayed still for a moment, the game counts it as
            your move. A hand reaching over the board, or the arm moving, is ignored until things settle.
          </p>
          <p>
            Calibration ties what the camera sees to where the arm can reach, so a pixel in the picture becomes a point
            in the robot’s own world.
          </p>
        </Stagger>

        <Stagger holdDelay={90} className="grid gap-3 sm:grid-cols-2 md:grid-cols-1">
          {MARKERS.map((marker) => (
            <Magnetic key={marker.name} strength={0.25} range={140}>
              <div className="rounded-2xl border bg-card/50 p-4">
                <div className="flex items-center gap-2 text-sm font-medium">
                  <AnimateIcon animateOnHover>
                    <Clapperboard size={16} />
                  </AnimateIcon>
                  {marker.name}
                </div>
                <p className="mt-1 text-sm text-muted-foreground">{marker.text}</p>
              </div>
            </Magnetic>
          ))}
        </Stagger>
      </div>
    </Section>
  );
}

export function TheArm() {
  return (
    <Section
      label="The arm"
      title="A robot that"
      gradient="places real pieces"
      intro="The thinking is the easy part. Moving a piece to exactly the right square is where the robot engineering is."
    >
      <Stagger holdDelay={120} className="grid gap-5 md:grid-cols-3">
        <FeatureCard Icon={Settings02} title="Kinova Gen3 Lite">
          A six-joint robot arm with a two-finger gripper. It is told where to put its gripper in the table’s own
          coordinates, and works out how to turn its joints to get there.
        </FeatureCard>
        <FeatureCard Icon={Notification01} title="Pick, carry, place">
          It comes down on top of one of its O pieces, closes the gripper, lifts, carries it over the chosen square,
          lowers it, lets go, and moves out of the way.
        </FeatureCard>
        <FeatureCard Icon={Sparkles} title="Checks itself">
          Every move is read back and compared with where it was meant to go. If a piece is dropped or the camera does
          not see it land, the game stops and asks you to put it right.
        </FeatureCard>
      </Stagger>
    </Section>
  );
}

const STEPS = [
  { id: 'place', title: 'You move', Icon: Sent, text: 'You place an X, or click a square. The game checks that the square is free.' },
  { id: 'see', title: 'Camera sees', Icon: Clapperboard, text: 'The camera reads the markers. Once the board is still, your move is accepted.' },
  { id: 'think', title: 'Robot thinks', Icon: Sparkles, text: 'Minimax picks the best square. The game manager sends it to the arm.' },
  { id: 'move', title: 'Arm plays', Icon: Settings02, text: 'The arm places its O, parks out of the way, and the camera confirms the piece landed. Your turn.' },
] as const;

export function TurnByTurn() {
  const [step, setStep] = useState<string>(STEPS[0].id);
  return (
    <Section
      label="One turn"
      title="From your move to"
      gradient="the robot’s reply"
      intro="Four steps, repeated until someone wins or the board is full."
    >
      <Effect {...rise}>
        <Tabs value={step} onValueChange={setStep} className="flex w-full flex-col items-center gap-6">
          <TabsHighlight className="absolute inset-0 z-0 rounded-lg bg-accent">
            <TabsList aria-label="Steps of a turn" className="flex flex-wrap items-center justify-center gap-1 text-sm">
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
          <TabsContents className="w-full max-w-[44rem] rounded-3xl border bg-card/40">
            {STEPS.map(({ id, title, Icon, text }) => (
              <TabsContent key={id} value={id} className="flex flex-col items-center gap-5 p-8 text-center md:p-12">
                <AnimateIcon animate loop loopDelay={900} animateOnHover>
                  <span className="flex size-16 items-center justify-center rounded-2xl bg-accent">
                    <Icon size={30} />
                  </span>
                </AnimateIcon>
                <h3 className="text-2xl font-medium">{title}</h3>
                <p className="max-w-[32rem] text-base text-balance text-muted-foreground">{text}</p>
              </TabsContent>
            ))}
          </TabsContents>
        </Tabs>
      </Effect>
    </Section>
  );
}

export function FinalCta({ className }: { className?: string }) {
  return (
    <section className={cn('mx-auto mt-36 flex w-full max-w-[800px] flex-col items-center px-5 text-center', className)}>
      <Stagger holdDelay={100} className="flex flex-col items-center">
        <h2 className="text-4xl font-semibold tracking-tight text-balance md:text-6xl">
          Think you can <GradientText text="beat it?" neon />
        </h2>
        <p className="mt-5 max-w-[32rem] text-lg text-balance text-muted-foreground">
          Start a game now. No robot needed: demo mode plays by the same rules.
        </p>
        <Magnetic strength={0.3} range={160} className="mt-8">
          <Shine loop loopDelay={1800} opacity={0.25} className="overflow-hidden rounded-lg">
            <Button asChild className={cn(primaryButton, 'h-12 px-8 text-base')}>
              <Link href="/play">Play now</Link>
            </Button>
          </Shine>
        </Magnetic>
      </Stagger>
    </section>
  );
}
