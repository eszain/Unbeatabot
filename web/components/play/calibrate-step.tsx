'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Wrench01Icon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { motion } from 'motion/react';
import { useEffect } from 'react';

import { accentButton, card, primaryButton } from '@/components/play/styles';
import { RecalibrateDialog } from '@/components/play/recalibrate-dialog';
import type { Calibration } from '@/lib/game/types';
import type { GameApi } from '@/lib/game/use-game';
import { Loading03 } from '@/registry/hugeicons/loading-03';

type Point = [number, number];

/** The board as the arm sees it from above: the arm is at the top, the camera at the bottom. */
function BoardPlan({ calibration }: { calibration: Calibration }) {
  const { corner_1: c1, corner_3: c3, corner_7: c7 } = calibration.corners;
  if (!c1 || !c3 || !c7) return null;
  const c9: Point = calibration.corners.corner_9 ?? [c3[0] + c7[0] - c1[0], c3[1] + c7[1] - c1[1]];
  const points = [c1, c3, c9, c7];
  const [xs, ys] = [points.map((p) => p[0]), points.map((p) => p[1])];
  const pad = 0.05;
  const [x0, x1, y0, y1] = [Math.min(...xs) - pad, Math.max(...xs) + pad, Math.min(...ys) - pad, Math.max(...ys) + pad];
  const [W, H] = [260, (260 * (x1 - x0)) / (y1 - y0)];
  const at = ([x, y]: Point) => [((y - y0) / (y1 - y0)) * W, ((x - x0) / (x1 - x0)) * H] as const;
  // a point inside the board: u along corner_1 -> corner_3, v along corner_1 -> corner_7
  const inside = (u: number, v: number): Point => [
    c1[0] + u * (c3[0] - c1[0]) + v * (c7[0] - c1[0]),
    c1[1] + u * (c3[1] - c1[1]) + v * (c7[1] - c1[1]),
  ];
  const line = (a: Point, b: Point, key: string) => {
    const [ax, ay] = at(a);
    const [bx, by] = at(b);
    return <line key={key} x1={ax} y1={ay} x2={bx} y2={by} stroke="currentColor" strokeWidth={1} opacity={0.35} />;
  };
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full max-w-[16rem] text-foreground" role="img" aria-label="The calibrated board seen from above">
      <motion.polygon
        points={points.map((p) => at(p).join(',')).join(' ')}
        fill="currentColor"
        fillOpacity={0.06}
        stroke="currentColor"
        strokeWidth={1.5}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
      />
      {[1, 2].flatMap((k) => [line(inside(k / 3, 0), inside(k / 3, 1), `v${k}`), line(inside(0, k / 3), inside(1, k / 3), `h${k}`)])}
      {[
        ['1', c1],
        ['3', c3],
        ['9', c9],
        ['7', c7],
      ].map(([label, p]) => {
        const [px, py] = at(p as Point);
        return (
          <g key={label as string}>
            <circle cx={px} cy={py} r={9} fill="var(--background)" stroke="currentColor" strokeWidth={1.5} />
            <text x={px} y={py + 3.5} textAnchor="middle" fontSize={10} fill="currentColor">
              {label as string}
            </text>
          </g>
        );
      })}
      <text x={W / 2} y={10} textAnchor="middle" fontSize={9} fill="currentColor" opacity={0.5}>
        arm side
      </text>
    </svg>
  );
}

const cm = (metres: number, digits = 2) => `${(metres * 100).toFixed(digits)} cm`;

export function CalibrateStep({ api, onContinue }: { api: GameApi; onContinue: () => void }) {
  const { calibration, connection, loadCalibration } = api;

  // the step is mounted before anything is connected, so load once the connection is up
  useEffect(() => {
    if (connection === 'connected') void loadCalibration();
  }, [connection, loadCalibration]);

  return (
    <div className="grid gap-5 md:grid-cols-[1.1fr_1fr]">
      <div className={card}>
        <h2 className="text-xl font-semibold">Calibration</h2>
        <p className="mt-1.5 text-sm text-muted-foreground">
          The robot already knows where the board is. It will play with the calibration saved in the lab, so there is nothing to do
          unless the board or the camera has moved.
        </p>

        {calibration ? (
          <dl className="mt-5 grid grid-cols-2 gap-3 text-sm">
            {(
              [
                ['Square size', cm(calibration.squareSize)],
                ['Table height', `${(calibration.tableZ * 1000).toFixed(1)} mm in the arm frame`],
                ['Robot pieces', `${calibration.tray} spots beside the board`],
                ['Source', calibration.source === 'robot' ? 'Saved on the robot' : 'Sample values (demo)'],
              ] as const
            ).map(([label, value]) => (
              <div key={label} className="rounded-xl border bg-background/60 p-3">
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="mt-0.5 font-medium">{value}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="mt-5 flex items-center gap-2 text-sm text-muted-foreground">
            <Loading03 size={16} animate loop />
            Loading the saved calibration
          </p>
        )}

        <div className="mt-6 flex flex-wrap gap-3">
          <Button onClick={onContinue} disabled={!calibration} className={primaryButton}>
            Use saved calibration
          </Button>
          <RecalibrateDialog api={api} onDone={() => void api.loadCalibration()}>
            <Button className={accentButton}>
              <HugeiconsIcon icon={Wrench01Icon} strokeWidth={2} size={16} />
              Recalibrate
            </Button>
          </RecalibrateDialog>
        </div>
      </div>

      <div className={`${card} flex flex-col items-center justify-center gap-3`}>
        {calibration ? <BoardPlan calibration={calibration} /> : null}
        <p className="text-center text-xs text-muted-foreground">
          The board as the robot places pieces on it, seen from above. Squares 1, 3, 9 and 7 are the corners.
        </p>
      </div>
    </div>
  );
}
