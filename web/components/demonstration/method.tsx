'use client';

import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { Tabs, TabsContent, TabsContents, TabsHighlight, TabsHighlightItem, TabsList, TabsTrigger } from '@animate-ui/react/primitives/tabs';
import { useShouldReduceMotion } from '@animate-ui/react/utils/motion';
import { useInView } from 'motion/react';
import { useEffect, useRef, useState } from 'react';

import { Chapter } from '@/components/demonstration/chapters';
import { CameraReads, GameLogic, RobotDecides } from '@/components/demonstration/code';
import { CodeSection } from '@/components/demonstration/code-section';
import { MovesSection, ParallaxSection, ReachSection } from '@/components/demonstration/kinematics';
import { rise, Stagger } from '@/components/site/reveal';

type Box = { id: string; x: number; y: number; w: number; name: string; note: string; dashed?: boolean };

// The diagram is drawn on a 1000 x 330 grid: what the camera sees flows right along the top row,
// what the arm does runs along the bottom.
const H = 64;
const BOXES: Box[] = [
  { id: 'camera', x: 20, y: 40, w: 140, name: 'Camera', note: 'LifeCam, 1280×720' },
  { id: 'markers', x: 210, y: 40, w: 160, name: 'marker_input', note: 'ArUco to board' },
  { id: 'game', x: 420, y: 40, w: 180, name: 'game_manager', note: 'turn loop, minimax' },
  { id: 'bridge', x: 650, y: 40, w: 140, name: 'web_bridge', note: 'HTTP and SSE' },
  { id: 'browser', x: 840, y: 40, w: 140, name: 'Browser', note: 'Next.js app' },
  { id: 'fake', x: 210, y: 226, w: 160, name: 'fake_arm', note: 'for rehearsal', dashed: true },
  { id: 'arm', x: 420, y: 226, w: 180, name: 'arm.py', note: 'pick, place, park' },
  { id: 'driver', x: 650, y: 226, w: 140, name: 'kinova_gen3', note: 'Kortex driver' },
  { id: 'robot', x: 840, y: 226, w: 140, name: 'Gen3 Lite', note: 'the arm' },
];

type Link = { d: string; label: string; lx: number; ly: number; dashed?: boolean; back?: boolean };

const LINKS: Link[] = [
  { d: 'M160 72 H210', label: 'frames', lx: 185, ly: 64 },
  { d: 'M370 64 H420', label: '/board_state', lx: 395, ly: 30 },
  { d: 'M600 64 H650', label: '/game_state', lx: 625, ly: 30 },
  { d: 'M650 84 H600', label: '/player_move', lx: 625, ly: 122, back: true },
  { d: 'M790 64 H840', label: 'SSE', lx: 815, ly: 30 },
  { d: 'M840 84 H790', label: 'POST', lx: 815, ly: 122, back: true },
  { d: 'M510 104 V226', label: 'pick, place', lx: 520, ly: 170 },
  { d: 'M600 258 H650', label: '/set_tool', lx: 625, ly: 216 },
  { d: 'M790 258 H840', label: 'Kortex API', lx: 815, ly: 216 },
  { d: 'M370 258 H420', label: 'same services', lx: 395, ly: 300, dashed: true },
];

/** The nodes and what passes between them. Dots run along each link while it is on screen. */
export function Architecture() {
  const ref = useRef<SVGSVGElement>(null);
  const visible = useInView(ref);
  const reduce = useShouldReduceMotion();
  const moving = visible && !reduce;
  return (
    <div className="overflow-x-auto rounded-3xl border bg-card/40 p-4 backdrop-blur md:p-6">
      <svg ref={ref} viewBox="0 0 1000 330" className="min-w-[760px]" role="img" aria-label="How the camera, the ROS nodes, the arm and the browser connect">
        {LINKS.map((link) => (
          <g key={link.label}>
            <path d={link.d} stroke="currentColor" strokeOpacity={0.35} strokeWidth={1.5} strokeDasharray={link.dashed ? '5 5' : undefined} fill="none" />
            <text x={link.lx} y={link.ly} textAnchor={link.label === 'pick, place' ? 'start' : 'middle'} fontSize={11} fill="currentColor" opacity={0.55} className="font-mono">
              {link.label}
            </text>
            {moving && !link.dashed && (
              <circle r={3} fill="currentColor">
                <animateMotion dur={link.back ? '1.9s' : '1.6s'} repeatCount="indefinite" path={link.d} />
              </circle>
            )}
          </g>
        ))}
        {BOXES.map((box) => (
          <g key={box.id}>
            <rect
              x={box.x}
              y={box.y}
              width={box.w}
              height={H}
              rx={14}
              className="fill-background"
              stroke="currentColor"
              strokeOpacity={box.dashed ? 0.35 : 0.22}
              strokeDasharray={box.dashed ? '6 5' : undefined}
            />
            <text x={box.x + box.w / 2} y={box.y + 28} textAnchor="middle" fontSize={15} fontWeight={600} fill="currentColor" className={box.name.includes('_') || box.name.includes('.') ? 'font-mono' : undefined}>
              {box.name}
            </text>
            <text x={box.x + box.w / 2} y={box.y + 47} textAnchor="middle" fontSize={11.5} fill="currentColor" opacity={0.55}>
              {box.note}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export const NOTES = [
  {
    title: 'One message for the whole game',
    text: 'game_manager publishes the game as one JSON message, /game_state, on every change: the board, whose turn it is, the score and what to tell you. The web page and the game screen only draw it.',
  },
  {
    title: 'Inputs can be swapped',
    text: 'A click on the web page, a typed square and a piece the camera sees all reach game_manager as the same kind of move, so the rest of the code does not care which one is in use.',
  },
  {
    title: 'The fake arm answers the same calls',
    text: 'fake_arm offers the same /home, /set_tool, /get_tool, /set_gripper and /get_gripper services as the driver, with the arm’s measured timing. Swapping it in is one launch argument, fake:=true.',
  },
];

const STATES = [
  {
    id: 'SETUP',
    what: 'Parks the arm out of the camera’s view and checks with the camera that the board starts empty.',
    next: ['PLAYER_TURN'],
    message: 'New game: you are X, the robot is O. Load the tray with O tokens.',
  },
  {
    id: 'PLAYER_TURN',
    what: 'Waits for your move: a new piece the camera has seen stay still for 1.5 s, or a click on the web page. A square that is already taken is refused.',
    next: ['ROBOT_TURN', 'GAME_OVER'],
    message: 'Your turn (X): place your token on the board (or enter its square).',
  },
  {
    id: 'ROBOT_TURN',
    what: 'Checks the camera agrees with the game, asks minimax for a square, picks a spare piece and places it. Then it parks and waits for the camera to see the new piece.',
    next: ['PLAYER_TURN', 'GAME_OVER', 'PICK_HELP', 'PLACE_HELP', 'BOARD_HELP'],
    message: 'The robot (O) is playing square 5. Keep clear of the arm.',
  },
  {
    id: 'PICK_HELP',
    what: 'No piece is in reach, or the fingers closed on nothing twice (the gripper read above 0.95). The arm moves clear and waits for you to stand a piece up and press Resume.',
    next: ['ROBOT_TURN'],
    message: 'HELP NEEDED: the camera sees no O piece the robot can reach. Stand one beside the board, marker up, where the camera can see it. Then send /resume.',
  },
  {
    id: 'PLACE_HELP',
    what: 'The place failed, or the camera cannot see the new piece on its square. Waits for you to put it right and press Resume.',
    next: ['PLAYER_TURN', 'GAME_OVER'],
    message: 'HELP NEEDED: the camera cannot see the O token on square 5. Make sure it is on that square. Then send /resume.',
  },
  {
    id: 'BOARD_HELP',
    what: 'The camera sees a different board from the game’s record, for example a piece moved by hand. It says which squares to fix and waits for Resume.',
    next: ['ROBOT_TURN', 'PLAYER_TURN'],
    message: 'HELP NEEDED: the camera sees a different board. Please clear square 4. Then send /resume.',
  },
  {
    id: 'GAME_OVER',
    what: 'Scores the game, puts every piece back where it started beside the board, and waits for a new game.',
    next: ['SETUP'],
    message: 'Game over: the robot wins. Check the pieces outside the board, then send /new_game.',
  },
];

/** The game manager's states. It steps through them on its own until you pick one. */
function TurnLoop() {
  const ref = useRef<HTMLDivElement>(null);
  const visible = useInView(ref);
  const reduce = useShouldReduceMotion();
  const [state, setState] = useState(STATES[0]!.id);
  const [touched, setTouched] = useState(false);

  useEffect(() => {
    if (touched || reduce || !visible) return;
    const timer = setInterval(() => {
      setState((s) => STATES[(STATES.findIndex((x) => x.id === s) + 1) % STATES.length]!.id);
    }, 3200);
    return () => clearInterval(timer);
  }, [touched, reduce, visible]);

  return (
    <Effect {...rise}>
      <div ref={ref}>
        <Tabs
          value={state}
          onValueChange={(value) => {
            setTouched(true);
            setState(value);
          }}
          orientation="vertical"
          className="grid gap-6 rounded-3xl border bg-card/40 p-4 backdrop-blur md:grid-cols-[15rem_minmax(0,1fr)] md:p-6"
        >
          <TabsHighlight className="absolute inset-0 z-0 rounded-xl bg-accent">
            <TabsList className="flex flex-col gap-1">
              {STATES.map((s) => (
                <TabsHighlightItem key={s.id} value={s.id}>
                  <TabsTrigger
                    value={s.id}
                    className="relative z-10 flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-left font-mono text-sm text-muted-foreground transition-colors data-[state=active]:text-foreground"
                  >
                    <span className={s.id.endsWith('HELP') ? 'size-1.5 rounded-full border border-current' : 'size-1.5 rounded-full bg-current'} />
                    {s.id}
                  </TabsTrigger>
                </TabsHighlightItem>
              ))}
            </TabsList>
          </TabsHighlight>
          <TabsContents className="min-w-0">
            {STATES.map((s) => (
              <TabsContent key={s.id} value={s.id} className="flex flex-col gap-5 p-1 md:p-3">
                <div className="font-mono text-2xl font-semibold">{s.id}</div>
                <p className="text-lg leading-relaxed text-muted-foreground">{s.what}</p>
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="text-muted-foreground">Next:</span>
                  {s.next.map((n) => (
                    <button
                      key={n}
                      type="button"
                      onClick={() => {
                        setTouched(true);
                        setState(n);
                      }}
                      className="rounded-md border px-2 py-0.5 font-mono text-xs transition-colors hover:bg-accent"
                    >
                      {n}
                    </button>
                  ))}
                </div>
                <div className="rounded-2xl border bg-background/60 p-4 font-mono text-[13px] leading-relaxed">
                  <div className="text-muted-foreground">{'{'}</div>
                  <div className="pl-4">
                    <span className="text-muted-foreground">&quot;state&quot;: </span>&quot;{s.id}&quot;,
                  </div>
                  <div className="pl-4">
                    <span className="text-muted-foreground">&quot;message&quot;: </span>&quot;{s.message}&quot;
                  </div>
                  <div className="text-muted-foreground">{'}'}</div>
                </div>
              </TabsContent>
            ))}
          </TabsContents>
        </Tabs>
      </div>
    </Effect>
  );
}

export function Method() {
  return (
    <Chapter
      index={1}
      summary="A few ROS 2 nodes, a camera, the arm and a web page. First how they fit together, then the parts that took the most care, with the real code and the equations behind them."
    >
      <CodeSection
        id="architecture"
        heading={{
          label: '2.1 Architecture',
          title: 'How the parts',
          gradient: 'talk',
          intro: 'Each box is its own program. They pass ROS 2 topics and services between them, and the web page joins through a small HTTP bridge.',
        }}
      >
        <Effect {...rise} zoom={{ initialScale: 0.97 }}>
          <Architecture />
        </Effect>
        <Stagger holdDelay={110} className="grid gap-6 md:grid-cols-3">
          {NOTES.map((note) => (
            <div key={note.title} className="border-l-2 pl-4">
              <div className="font-medium">{note.title}</div>
              <p className="mt-1.5 text-[15px] leading-relaxed text-muted-foreground">{note.text}</p>
            </div>
          ))}
        </Stagger>
      </CodeSection>

      <CodeSection
        id="turn-loop"
        heading={{
          label: '2.2 Turn loop',
          title: 'A game as',
          gradient: 'seven states',
          intro: 'game_manager is a state machine. Anything that goes wrong sends it to a help state that tells you what to fix, and it carries on from there once you press Resume.',
        }}
      >
        <TurnLoop />
      </CodeSection>

      <GameLogic />
      <CameraReads />
      <ParallaxSection />
      <RobotDecides />
      <ReachSection />
      <MovesSection />
    </Chapter>
  );
}
