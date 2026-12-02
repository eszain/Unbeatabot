'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
import { SlidingNumber } from '@animate-ui/react/primitives/texts/sliding-number';
import { cn } from 'cn';
import { motion } from 'motion/react';
import { useState, type ReactNode } from 'react';

import { CodeHeading } from '@/components/demonstration/code-section';
import { rise, Stagger } from '@/components/site/reveal';
import { Slider } from '@/components/ui/slider';
import {
  BOARD,
  SHOULDER_OFFSET,
  TOOL_OVERHEAD,
  TOOL_SPEED,
  WRIST_LIMIT,
  WRIST_OVERHEAD,
  WRIST_SPEED,
  baseAngle,
  moveSeconds,
  squareCentre,
  wristAngle,
  wristReachable,
} from '@/lib/kinematics';

/** A line of typeset maths: italic variables, subscripts, a serif face. */
function Equation({ children, label }: { children: ReactNode; label: string }) {
  return (
    <div className="rounded-2xl border bg-background/60 px-5 py-4">
      <div className="text-xs font-medium tracking-wide text-muted-foreground uppercase">{label}</div>
      <div className="mt-2 font-serif text-xl leading-relaxed md:text-2xl">{children}</div>
    </div>
  );
}

function Control({
  label,
  unit,
  value,
  min,
  max,
  step,
  onChange,
}: {
  label: string;
  unit: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (value: number) => void;
}) {
  return (
    <div>
      <div className="mb-2 flex items-baseline justify-between text-sm">
        <span className="font-medium">{label}</span>
        <span className="text-muted-foreground tabular-nums">
          {value} {unit}
        </span>
      </div>
      <Slider value={[value]} min={min} max={max} step={step} onValueChange={([v]) => onChange(v!)} aria-label={label} />
    </div>
  );
}

function Readout({ label, value, unit, decimals = 1 }: { label: ReactNode; value: number | null; unit: string; decimals?: number }) {
  return (
    <div className="rounded-2xl border bg-background/60 p-4">
      <div className="text-sm text-muted-foreground">{label}</div>
      <div className="mt-1 flex items-baseline gap-1 text-3xl font-semibold tabular-nums">
        {value === null ? (
          <span className="text-muted-foreground">too close</span>
        ) : (
          <>
            <SlidingNumber number={Math.abs(value)} decimalPlaces={decimals} />
            {value < 0 && <span className="order-first">−</span>}
            <span className="text-lg font-normal text-muted-foreground">{unit}</span>
          </>
        )}
      </div>
    </div>
  );
}

/** A card that tilts a little under the pointer and fills its grid cell. */
function Panel({ children }: { children: ReactNode }) {
  return (
    <Effect {...rise} zoom={{ initialScale: 0.96 }}>
      <Tilt maxTilt={2.5} className="h-full">
        <TiltContent className="flex h-full flex-col gap-5 rounded-3xl border bg-card/60 p-6 backdrop-blur md:p-8">{children}</TiltContent>
      </Tilt>
    </Effect>
  );
}

/** The arm seen from above: base at the top, the tool at (x, y), the wrist's yaw as a short bar. */
function PlanView({ x, y, yaw, ok }: { x: number; y: number; yaw: number; ok: boolean }) {
  const scale = 400;
  const at = (px: number, py: number) => [150 + py * scale, 12 + px * scale] as const;
  const [bx, by] = at(0, 0);
  const [tx, ty] = at(x, y);
  const rad = (yaw * Math.PI) / 180;
  const dx = Math.sin(rad) * 20;
  const dy = Math.cos(rad) * 20;
  const [cx, cy] = at(BOARD.corner1[0], BOARD.corner1[1]);
  return (
    <svg viewBox="0 0 300 250" className="w-full" role="img" aria-label="The arm from above">
      <rect x={cx} y={cy} width={(BOARD.corner3[1] - BOARD.corner1[1]) * scale} height={(BOARD.corner7[0] - BOARD.corner1[0]) * scale} rx={6} fill="currentColor" fillOpacity={0.06} stroke="currentColor" strokeOpacity={0.25} />
      <text x={150} y={cy + 14} textAnchor="middle" fontSize={9} fill="currentColor" opacity={0.4}>
        board
      </text>
      <line x1={bx} y1={by} x2={tx} y2={ty} stroke="currentColor" strokeOpacity={0.35} strokeDasharray="4 4" />
      <circle cx={bx} cy={by} r={7} fill="currentColor" />
      <motion.g animate={{ x: tx, y: ty }} transition={{ type: 'spring', stiffness: 220, damping: 26 }}>
        <line x1={-dx} y1={-dy} x2={dx} y2={dy} strokeWidth={4} strokeLinecap="round" className={ok ? 'stroke-foreground' : 'stroke-muted-foreground'} />
        <circle r={5} className={ok ? 'fill-foreground' : 'fill-muted-foreground'} />
      </motion.g>
    </svg>
  );
}

export function ReachSection() {
  const [x, setX] = useState(34);
  const [y, setY] = useState(10);
  const [yaw, setYaw] = useState(175);
  const base = baseAngle(x / 100, y / 100);
  const wrist = wristAngle(x / 100, y / 100, yaw);
  const ok = wristReachable(wrist);
  return (
    <section id="reach" className="mx-auto mt-32 w-full max-w-[1200px] scroll-mt-36 px-5">
      <CodeHeading
        label="2.7 Kinematics: reach"
        title="Which way do the"
        gradient="joints turn?"
        intro="With the gripper pointing straight down, two of the arm's six joint angles follow from where the tool is and how the gripper is turned. Move the sliders."
      />
      <div className="mt-12 grid items-stretch gap-6 lg:grid-cols-2">
        <Stagger holdDelay={110} className="flex flex-col gap-4">
          <Equation label="Joint 1: the base">
            <i>θ</i>
            <sub>1</sub> = atan2(<i>y</i>, <i>x</i>) + arcsin(<i>d</i> / <i>r</i>)
          </Equation>
          <Equation label="Joint 6: the wrist">
            <i>θ</i>
            <sub>6</sub> = 180° + <i>θ</i>
            <sub>1</sub> − <i>ψ</i>
          </Equation>
          <Equation label="Limit">
            |<i>θ</i>
            <sub>6</sub>| ≤ {WRIST_LIMIT}°
          </Equation>
          <p className="px-1 text-base leading-relaxed text-muted-foreground">
            Here <i>r</i> = √(<i>x</i>² + <i>y</i>²) is the tool's distance from the base axis, <i>d</i> = {SHOULDER_OFFSET} m is how far the shoulder sits to the side of that axis, and{' '}
            <i>ψ</i> is the gripper's yaw. Joint 1 turns a little past the direction of the target because the shoulder is off to one side, and the wrist makes up the difference. An X can be gripped at four yaws 90° apart, so the code picks the one the wrist can reach.
          </p>
        </Stagger>

        <Panel>
          <div className="grid gap-5 sm:grid-cols-[1fr_1fr]">
            <div className="flex flex-col gap-5">
              <Control label="Forward x" unit="cm" value={x} min={10} max={55} step={1} onChange={setX} />
              <Control label="Sideways y" unit="cm" value={y} min={-30} max={30} step={1} onChange={setY} />
              <Control label="Gripper yaw ψ" unit="°" value={yaw} min={-180} max={180} step={1} onChange={setYaw} />
            </div>
            <PlanView x={x / 100} y={y / 100} yaw={yaw} ok={ok} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Readout label={<>Joint 1 <i className="font-serif">θ</i><sub>1</sub></>} value={base} unit="°" />
            <Readout label={<>Joint 6 <i className="font-serif">θ</i><sub>6</sub></>} value={wrist} unit="°" />
          </div>
          <div className={cn('rounded-xl border px-4 py-3 text-sm', ok ? 'bg-accent/40' : 'border-dashed text-muted-foreground')}>
            {wrist === null
              ? 'Too close to the base: the tool cannot point down there.'
              : ok
                ? 'The wrist can turn that far: this yaw works.'
                : `The wrist would have to turn ${Math.abs(wrist).toFixed(0)}°, past its ${WRIST_LIMIT}° limit. The code would pick another yaw.`}
          </div>
        </Panel>
      </div>
    </section>
  );
}

export function MovesSection() {
  const [square, setSquare] = useState(5);
  const [distance, setDistance] = useState(25);
  const [turn, setTurn] = useState(90);
  const [cx, cy] = squareCentre(square);
  const time = moveSeconds(distance / 100, turn);
  return (
    <section id="moves" className="mx-auto mt-32 w-full max-w-[1200px] scroll-mt-36 px-5">
      <CodeHeading
        label="2.8 Kinematics: moves"
        title="From a square to"
        gradient="a move"
        intro="Two more equations decide where the arm goes and how long it takes to get there."
      />
      <div className="mt-12 grid items-stretch gap-6 lg:grid-cols-2">
        <Panel>
          <Equation label="The centre of a square">
            <b className="font-normal">p</b> = <b className="font-normal">c</b>
            <sub>1</sub> + (<i>j</i> + ½) <i>s</i> <b className="font-normal">r̂</b> + (<i>i</i> + ½) <i>s</i> <b className="font-normal">ĉ</b>
          </Equation>
          <p className="text-sm leading-relaxed text-muted-foreground">
            <b className="font-medium text-foreground">c</b>
            <sub>1</sub> is the board's corner next to square 1, <i>s</i> = {(BOARD.size * 100).toFixed(2)} cm is the square size, <i>i</i> and <i>j</i> are the row and column, and r̂ and ĉ are unit vectors along the board's edges (from the calibrated corners), so a tilted board still works. Pick a square:
          </p>
          <div className="grid grid-cols-3 gap-2 self-center">
            {Array.from({ length: 9 }, (_, i) => (
              <Button
                key={i}
                onClick={() => setSquare(i + 1)}
                aria-label={`Square ${i + 1}`}
                className={cn(
                  'flex size-14 items-center justify-center rounded-xl border text-lg font-medium transition-colors',
                  square === i + 1 ? 'border-foreground bg-foreground text-background' : 'bg-background/60 hover:bg-accent',
                )}
              >
                {i + 1}
              </Button>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Readout label="x (toward the camera)" value={cx * 100} unit="cm" />
            <Readout label="y (toward the X side)" value={cy * 100} unit="cm" />
          </div>
        </Panel>

        <Panel>
          <Equation label="How long a move takes (measured on the lab arm)">
            <i>t</i> = max(<i>t</i>
            <sub>0</sub> + <i>d</i> / <i>v</i>, <i>w</i>
            <sub>0</sub> + Δ<i>ψ</i> / <i>ω</i>)
          </Equation>
          <p className="text-sm leading-relaxed text-muted-foreground">
            <i>d</i> is how far the tool moves and Δ<i>ψ</i> how far the wrist turns. Whichever takes longer sets the time. Measured: <i>t</i>
            <sub>0</sub> = {TOOL_OVERHEAD} s, <i>v</i> = {TOOL_SPEED} m/s, <i>w</i>
            <sub>0</sub> = {WRIST_OVERHEAD} s, <i>ω</i> = {WRIST_SPEED}°/s. This is why the robot turns the wrist as little as it can.
          </p>
          <Control label="Tool distance d" unit="cm" value={distance} min={0} max={60} step={1} onChange={setDistance} />
          <Control label="Wrist turn Δψ" unit="°" value={turn} min={0} max={180} step={1} onChange={setTurn} />
          <div className="grid grid-cols-3 gap-3">
            <Readout label="Translate" value={time.translate} unit="s" decimals={2} />
            <Readout label="Wrist" value={time.wrist} unit="s" decimals={2} />
            <Readout label="Move takes" value={time.total} unit="s" decimals={2} />
          </div>
        </Panel>
      </div>
    </section>
  );
}

// The lab camera's lens sits 31.4 cm above the table (calibrated lens z 0.312 m, table z -0.002 m).
const CAMERA_HEIGHT = 31.4;
const SQUARE = BOARD.size * 100;

/** The camera, a piece and the ray between them, from the side, to scale: 6.5 px per cm, camera at the right. */
function SideView({ height, distance, shift }: { height: number; distance: number; shift: number }) {
  const k = 6.5;
  const table = 222;
  const camera = { x: 392, y: table - CAMERA_HEIGHT * k };
  const piece = camera.x - distance * k;
  const top = table - height * k;
  const seen = camera.x - (distance + shift) * k;
  return (
    <svg viewBox="0 0 420 256" className="w-full" role="img" aria-label="Side view of the camera, a piece and where its marker appears">
      <line x1={0} y1={table} x2={420} y2={table} stroke="currentColor" strokeOpacity={0.3} />
      <rect x={camera.x - 5} y={camera.y - 9} width={24} height={18} rx={4} fill="currentColor" />
      <circle cx={camera.x} cy={camera.y} r={4} className="fill-background" />
      <line x1={camera.x} y1={camera.y + 9} x2={camera.x} y2={table} stroke="currentColor" strokeOpacity={0.2} strokeDasharray="3 4" />
      <text x={camera.x - 12} y={camera.y + 4} textAnchor="end" fontSize={11} fill="currentColor" opacity={0.6}>
        camera, {CAMERA_HEIGHT} cm up
      </text>
      <line x1={camera.x} y1={camera.y} x2={seen} y2={table} stroke="currentColor" strokeOpacity={0.45} strokeDasharray="5 4" />
      <rect x={piece - 12} y={top} width={24} height={Math.max(height * k, 0.5)} rx={2} fill="currentColor" fillOpacity={0.18} stroke="currentColor" strokeOpacity={0.5} />
      <circle cx={piece} cy={top} r={3.5} fill="currentColor" />
      <text x={piece + 16} y={top - 6} fontSize={11} fill="currentColor" opacity={0.6}>
        marker
      </text>
      <circle cx={seen} cy={table} r={4} fill="none" stroke="currentColor" strokeWidth={1.5} />
      <line x1={seen} y1={table + 13} x2={piece} y2={table + 13} stroke="currentColor" strokeWidth={3} strokeLinecap="round" />
      <text x={(seen + piece) / 2} y={table + 30} textAnchor="middle" fontSize={12} fill="currentColor">
        s
      </text>
      <text x={Math.max(seen - 6, 28)} y={table + 30} textAnchor="end" fontSize={11} fill="currentColor" opacity={0.6}>
        seen
      </text>
    </svg>
  );
}

export function ParallaxSection() {
  const [height, setHeight] = useState(2.3);
  const [distance, setDistance] = useState(38);
  const shift = (height * distance) / (CAMERA_HEIGHT - height);
  return (
    <section id="parallax" className="mx-auto mt-32 w-full max-w-[1200px] scroll-mt-36 px-5">
      <CodeHeading
        label="2.5 Camera geometry"
        title="Markers above"
        gradient="the table"
        intro="A piece's marker is on its top, 2 to 3 cm above the board, and the camera looks at it from the side. Seen from there, the marker lands on the wrong spot."
      />
      <div className="mt-12 grid items-stretch gap-6 lg:grid-cols-2">
        <Panel>
          <SideView height={height} distance={distance} shift={shift} />
          <Control label="Marker height h" unit="cm" value={height} min={0} max={5} step={0.1} onChange={setHeight} />
          <Control label="Distance from under the camera D" unit="cm" value={distance} min={10} max={50} step={1} onChange={setDistance} />
          <div className="grid grid-cols-2 gap-3">
            <Readout label="Seen too far by s" value={shift} unit="cm" />
            <Readout label="Share of a square" value={(shift / SQUARE) * 100} unit="%" decimals={0} />
          </div>
        </Panel>

        <Stagger holdDelay={110} className="flex flex-col gap-4">
          <Equation label="How far off it looks">
            <i>s</i> = <i>h</i> <i>D</i> / (<i>H</i> − <i>h</i>)
          </Equation>
          <Equation label="Where it really is">
            <b className="font-normal">p</b> = <b className="font-normal">c</b> + ((<i>H</i> − <i>h</i>) / <i>H</i>) (<b className="font-normal">q</b> − <b className="font-normal">c</b>)
          </Equation>
          <p className="px-1 text-base leading-relaxed text-muted-foreground">
            <i>H</i> = {CAMERA_HEIGHT} cm is the camera's height above the table and <i>D</i> how far the piece stands from the point under it. An X's marker sits <i>h</i> = 2.3 cm up, so at
            38 cm it looks 3 cm too far away, a quarter of a square: enough to grip beside the piece or read it on the wrong square.
          </p>
          <p className="px-1 text-base leading-relaxed text-muted-foreground">
            The fix uses the camera's position <b className="font-medium text-foreground">c</b>, which the calibration finds from the piece tops you touch with the gripper. The board's homography gives{' '}
            <b className="font-medium text-foreground">q</b>, where the ray through the marker meets the table, and the marker is the point on that ray at height <i>h</i>. In the code this is{' '}
            <code className="rounded bg-accent px-1.5 py-0.5 font-mono text-[0.85em]">Calibration.to_arm(pixel, z)</code>.
          </p>
        </Stagger>
      </div>
    </section>
  );
}
