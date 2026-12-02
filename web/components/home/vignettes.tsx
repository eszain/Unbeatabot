'use client';

import { AnimateIcon } from '@animate-ui/react/icons';
import { MotionGrid, MotionGridCells, type Frames } from '@animate-ui/react/primitives/motion-grid';
import {
  Tabs as AnimateTabs,
  TabsContent,
  TabsContents,
  TabsHighlight,
  TabsHighlightItem,
  TabsList,
  TabsTrigger,
} from '@animate-ui/react/primitives/tabs';
import { SlidingNumber } from '@animate-ui/react/primitives/texts/sliding-number';
import { useShouldReduceMotion } from '@animate-ui/react/utils/motion';
import { createContext, use, useEffect, useRef, useState, type ComponentType, type ReactNode } from 'react';

import { Mark } from '@/components/play/marks';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import type { Shape } from '@/lib/game/types';
import { CheckmarkCircle02 } from '@/registry/hugeicons/checkmark-circle-02';
import { Clapperboard } from '@/registry/hugeicons/clapperboard';
import { Sent } from '@/registry/hugeicons/sent';
import { Settings02 } from '@/registry/hugeicons/settings-02';
import { Sparkles } from '@/registry/hugeicons/sparkles';

const PausedContext = createContext(false);

export function AutoplayScope({ paused, children }: { paused: boolean; children: ReactNode }) {
  return <PausedContext value={paused}>{children}</PausedContext>;
}

/** Calls `step` every `every` milliseconds while the card is on screen and not hovered. */
function useAutoplay(step: () => void, every: number, offset = 0) {
  const paused = use(PausedContext);
  const reduce = useShouldReduceMotion();
  const stepRef = useRef(step);
  useEffect(() => {
    stepRef.current = step;
  });
  useEffect(() => {
    if (paused || reduce) return;
    let interval: ReturnType<typeof setInterval> | undefined;
    const start = setTimeout(() => {
      stepRef.current();
      interval = setInterval(() => stepRef.current(), every);
    }, offset);
    return () => {
      clearTimeout(start);
      clearInterval(interval);
    };
  }, [paused, reduce, every, offset]);
}

// A game that plays itself: the squares that are filled, in order, and who filled them.
const GAME: [number, Shape][] = [[4, 'X'], [0, 'O'], [2, 'X'], [6, 'O'], [8, 'X'], [1, 'O']];

function BoardVignette() {
  const [moves, setMoves] = useState(0);
  useAutoplay(() => setMoves((m) => (m + 1) % (GAME.length + 2)), 900);
  const shown = GAME.slice(0, moves);
  return (
    <div className="grid size-32 grid-cols-3 grid-rows-3">
      {Array.from({ length: 9 }, (_, i) => {
        const piece = shown.find(([square]) => square === i);
        return (
          <div
            key={i}
            className={`flex items-center justify-center p-2 ${i % 3 < 2 ? 'border-r' : ''} ${i < 6 ? 'border-b' : ''}`}
          >
            {piece && <Mark key={`${i}-${moves}`} shape={piece[1]} />}
          </div>
        );
      })}
    </div>
  );
}

function ScoreVignette() {
  const [score, setScore] = useState([2, 5, 1]);
  useAutoplay(() => setScore(([a, b, c]) => (b! >= 7 ? [2, 5, 1] : [a!, b! + 1, c! + (b! % 2)])), 1400);
  return (
    <div className="flex gap-6">
      {['You', 'Robot', 'Draws'].map((label, i) => (
        <div key={label} className="text-center">
          <div className="flex justify-center text-3xl font-semibold tabular-nums">
            <SlidingNumber number={score[i]!} />
          </div>
          <div className="mt-0.5 text-xs text-muted-foreground">{label}</div>
        </div>
      ))}
    </div>
  );
}

// The grid scans the squares one by one, then settles on its choice.
const SCAN: Frames = [
  ...[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => [[i % 3, Math.floor(i / 3)]] as Frames[number]),
  [[1, 1]],
  [[1, 1]],
  [],
];

function MinimaxVignette() {
  const paused = use(PausedContext);
  return (
    <MotionGrid gridSize={[3, 3]} frames={SCAN} duration={220} animate={!paused} className="gap-1.5">
      <MotionGridCells className="size-7 rounded-md bg-accent transition-colors duration-300 data-[active=true]:bg-sky-500" />
    </MotionGrid>
  );
}

// A made-up 5x5 marker that "locks on" when the camera finds it.
const MARKER = [
  [1, 1, 1, 1, 1],
  [1, 0, 1, 0, 1],
  [1, 1, 0, 1, 1],
  [1, 0, 0, 1, 1],
  [1, 1, 1, 1, 1],
];

function CameraVignette() {
  const [locked, setLocked] = useState(false);
  useAutoplay(() => setLocked((v) => !v), 1500);
  return (
    <div className="flex flex-col items-center gap-3">
      <div
        className={`grid grid-cols-5 gap-0.5 rounded-md border-2 p-1 transition-colors duration-500 ${locked ? 'border-foreground' : 'border-transparent'}`}
      >
        {MARKER.flat().map((cell, i) => (
          <span key={i} className={`size-4 rounded-[2px] ${cell ? 'bg-foreground' : 'bg-background'}`} />
        ))}
      </div>
      <span className="text-xs text-muted-foreground">{locked ? 'Marker found' : 'Looking'}</span>
    </div>
  );
}

// Calibration: the board's corners 1, 3 and 7 are touched in turn, which fixes the whole board.
const CORNERS = ['left-0 top-0', 'right-0 top-0', 'bottom-0 left-0'];

function CalibrationVignette() {
  const [step, setStep] = useState(0);
  useAutoplay(() => setStep((s) => (s + 1) % (CORNERS.length + 1)), 900);
  return (
    <div className="flex flex-col items-center gap-3">
      <div className="relative size-24 rounded-sm border">
        {CORNERS.map((position, i) => (
          <span
            key={position}
            className={`absolute size-3 rounded-full transition-colors duration-300 ${position} -m-1.5 ${step > i ? 'bg-foreground' : 'bg-accent'}`}
          />
        ))}
      </div>
      <span className="text-xs text-muted-foreground">{step === 0 ? 'Touch corner 1' : step < 3 ? `Touch corner ${step * 2 + 1}` : 'Board located'}</span>
    </div>
  );
}

// The two joint angles the arm works out for each square.
const JOINTS = [[27, 32], [41, 18], [12, 75], [58, 104]];

function JointsVignette() {
  const [step, setStep] = useState(0);
  useAutoplay(() => setStep((s) => (s + 1) % JOINTS.length), 1400);
  return (
    <div className="flex gap-8">
      {['Joint 1', 'Joint 6'].map((label, i) => (
        <div key={label} className="text-center">
          <div className="flex justify-center text-3xl font-semibold tabular-nums">
            <SlidingNumber number={JOINTS[step]![i]!} />°
          </div>
          <div className="mt-0.5 text-xs text-muted-foreground">{label}</div>
        </div>
      ))}
    </div>
  );
}

const TURN = [
  { value: 'you', label: 'You', text: 'You place an X.' },
  { value: 'camera', label: 'Camera', text: 'The camera sees it.' },
  { value: 'robot', label: 'Robot', text: 'Minimax picks a square.' },
];

function TurnVignette() {
  const [value, setValue] = useState('you');
  useAutoplay(() => setValue((v) => TURN[(TURN.findIndex((t) => t.value === v) + 1) % TURN.length]!.value), 1700);
  return (
    <AnimateTabs value={value} onValueChange={setValue} className="flex w-56 flex-col gap-3">
      <TabsHighlight className="absolute inset-0 z-0 rounded-md bg-background shadow-sm">
        <TabsList className="flex rounded-lg bg-accent p-1 text-xs">
          {TURN.map((t) => (
            <TabsHighlightItem key={t.value} value={t.value} className="flex-1">
              <TabsTrigger value={t.value} className="relative z-10 w-full rounded-md px-2 py-1">
                {t.label}
              </TabsTrigger>
            </TabsHighlightItem>
          ))}
        </TabsList>
      </TabsHighlight>
      <TabsContents className="text-sm text-muted-foreground">
        {TURN.map((t) => (
          <TabsContent key={t.value} value={t.value} className="px-1 py-2">
            {t.text}
          </TabsContent>
        ))}
      </TabsContents>
    </AnimateTabs>
  );
}

// Two questions, so the open answer fits inside the card.
const FAQ = [
  ['Who goes first?', 'You do, as X.'],
  ['Needs a robot?', 'Demo mode does not.'],
] as const;

function FaqVignette() {
  const [open, setOpen] = useState('0');
  useAutoplay(() => setOpen((o) => String((Number(o) + 1) % FAQ.length)), 1800);
  return (
    <Accordion type="single" collapsible value={open} onValueChange={setOpen} className="w-56">
      {FAQ.map(([q, a], i) => (
        <AccordionItem key={q} value={String(i)}>
          <AccordionTrigger className="py-2">{q}</AccordionTrigger>
          <AccordionContent className="text-muted-foreground">{a}</AccordionContent>
        </AccordionItem>
      ))}
    </Accordion>
  );
}

const CHECKS = [
  ['Bridge', Sent],
  ['Game manager', Sparkles],
  ['Robot arm', Settings02],
  ['Camera', Clapperboard],
] as const;

function StatusVignette() {
  const [ready, setReady] = useState(0);
  useAutoplay(() => setReady((r) => (r + 1) % (CHECKS.length + 2)), 700);
  const paused = use(PausedContext);
  return (
    <ul className="flex w-48 flex-col gap-2">
      {CHECKS.map(([name, Icon], i) => (
        <li key={name} className="flex items-center gap-2 text-sm">
          <AnimateIcon animate={!paused && ready > i} loop={false}>
            <Icon size={16} />
          </AnimateIcon>
          <span className={ready > i ? 'text-foreground' : 'text-muted-foreground'}>{name}</span>
          <span className="ml-auto flex size-5 items-center justify-center text-foreground">
            {ready > i && <CheckmarkCircle02 size={18} animate />}
          </span>
        </li>
      ))}
    </ul>
  );
}

export const VIGNETTES: { title: string; Vignette: ComponentType }[] = [
  { title: 'The board', Vignette: BoardVignette },
  { title: 'Score', Vignette: ScoreVignette },
  { title: 'Minimax', Vignette: MinimaxVignette },
  { title: 'Camera', Vignette: CameraVignette },
  { title: 'Calibration', Vignette: CalibrationVignette },
  { title: 'Joint angles', Vignette: JointsVignette },
  { title: 'One turn', Vignette: TurnVignette },
  { title: 'Good to know', Vignette: FaqVignette },
  { title: 'Connection', Vignette: StatusVignette },
];
