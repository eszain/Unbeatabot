'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { AlertCircleIcon, Tick02Icon, Wrench01Icon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { useMemo, useState, type ReactNode } from 'react';

import { Command } from '@/components/play/command';
import { accentButton, primaryButton } from '@/components/play/styles';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';
import { Input } from '@/components/ui/base-ui/input';
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import type { CalibrationFinishResult, CalibrationSession, CalibrationStep, Point3D } from '@/lib/game/types';
import type { GameApi } from '@/lib/game/use-game';
import { CheckmarkCircle02 } from '@/registry/hugeicons/checkmark-circle-02';
import { Loading03 } from '@/registry/hugeicons/loading-03';

type Phase = 'start' | 'stepping' | 'summary';
type BusyAction = 'start' | 'record' | 'skip' | 'finish' | null;

export type RecalibrateDialogProps = {
  children: ReactNode;
  api: Pick<
    GameApi,
    'mode' | 'status' | 'startCalibration' | 'recordCalibration' | 'skipCalibration' | 'finishCalibration'
  >;
  onDone: () => void;
};

function parseXyz(raw: string): Point3D | null {
  const parts = raw
    .trim()
    .split(/[\s,]+/)
    .filter(Boolean);
  if (parts.length !== 3) return null;
  const nums = parts.map(Number);
  if (nums.some((n) => !Number.isFinite(n))) return null;
  return [nums[0], nums[1], nums[2]];
}

function formatXyz(xyz: Point3D): string {
  return xyz.map((v) => v.toFixed(3)).join(', ');
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

function pickNextMarkerId(session: CalibrationSession, preferredId?: number | null): number | null {
  if (session.steps.length === 0) return null;
  if (session.currentIndex >= 0 && session.currentIndex < session.steps.length) {
    return session.steps[session.currentIndex].id;
  }
  const firstPending = session.steps.find((s) => s.status === 'pending');
  if (firstPending) return firstPending.id;
  if (preferredId != null && session.steps.some((s) => s.id === preferredId)) {
    return preferredId;
  }
  return session.steps[session.steps.length - 1].id;
}

function MarkerPill({
  step,
  active,
  onSelect,
}: {
  step: CalibrationStep;
  active: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={cn(
        'flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-left text-xs transition-colors',
        step.status === 'recorded' && 'border-emerald-500/40 bg-emerald-500/10 text-foreground',
        step.status === 'skipped' && 'border-dashed border-border/70 bg-muted/40 text-muted-foreground',
        step.status === 'pending' && 'bg-background/70 text-foreground hover:bg-accent/50',
        active && 'border-primary ring-2 ring-primary/40',
      )}
    >
      <span className="font-mono font-semibold">#{step.id}</span>
      <span className="truncate max-w-[9rem]">{step.role}</span>
      {step.status === 'recorded' ? (
        <HugeiconsIcon icon={Tick02Icon} strokeWidth={2.5} size={13} className="shrink-0 text-emerald-500" />
      ) : step.status === 'skipped' ? (
        <span className="text-[10px] uppercase tracking-wide opacity-70">skip</span>
      ) : step.required ? (
        <span className="text-[10px] font-medium text-amber-500">min</span>
      ) : null}
    </button>
  );
}

/** Interactive gamepad-touch calibration wizard backed by web_bridge.py (or simulated in Demo mode). */
export function RecalibrateDialog({ children, api, onDone }: RecalibrateDialogProps) {
  const [open, setOpen] = useState(false);
  const [phase, setPhase] = useState<Phase>('start');
  const [busy, setBusy] = useState<BusyAction>(null);
  const [error, setError] = useState<string | null>(null);

  const [cameraOverride, setCameraOverride] = useState('');
  const [viewOverride, setViewOverride] = useState('');

  const [session, setSession] = useState<CalibrationSession | null>(null);
  const [selectedMarkerId, setSelectedMarkerId] = useState<number | null>(null);
  const [manualXyz, setManualXyz] = useState('');
  const [cameraAtInput, setCameraAtInput] = useState('');
  const [finishResult, setFinishResult] = useState<CalibrationFinishResult | null>(null);

  const isDemo = api.mode === 'demo';

  const activeStep = useMemo(() => {
    if (!session || session.steps.length === 0) return null;
    if (selectedMarkerId != null) {
      const found = session.steps.find((s) => s.id === selectedMarkerId);
      if (found) return found;
    }
    if (session.currentIndex >= 0 && session.currentIndex < session.steps.length) {
      return session.steps[session.currentIndex];
    }
    return session.steps[0];
  }, [session, selectedMarkerId]);

  const boardSteps = useMemo(() => session?.steps.filter((s) => s.kind === 'board') ?? [], [session]);
  const pieceSteps = useMemo(() => session?.steps.filter((s) => s.kind === 'piece') ?? [], [session]);

  const progressPercent = useMemo(() => {
    if (!session || session.steps.length === 0) return 0;
    const visited = session.steps.filter((s) => s.status !== 'pending').length;
    return Math.round((visited / session.steps.length) * 100);
  }, [session]);

  const resetWizard = () => {
    setPhase('start');
    setSession(null);
    setSelectedMarkerId(null);
    setManualXyz('');
    setCameraAtInput('');
    setFinishResult(null);
    setError(null);
    setBusy(null);
  };

  const handleOpenChange = (nextOpen: boolean) => {
    setOpen(nextOpen);
    if (!nextOpen && phase === 'summary') {
      resetWizard();
    }
  };

  const handleStart = async () => {
    setBusy('start');
    setError(null);
    try {
      const next = await api.startCalibration({
        camera: cameraOverride.trim() || undefined,
        view: viewOverride.trim() || undefined,
      });
      setSession(next);
      setSelectedMarkerId(pickNextMarkerId(next));
      setManualXyz('');
      setFinishResult(null);
      setPhase('stepping');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const handleRecord = async (overrideXyz?: Point3D) => {
    if (!activeStep) return;
    setBusy('record');
    setError(null);
    try {
      const next = await api.recordCalibration({
        markerId: activeStep.id,
        sessionId: session?.sessionId,
        ...(overrideXyz ? { xyz: overrideXyz } : {}),
      });
      setSession(next);
      setSelectedMarkerId(pickNextMarkerId(next, activeStep.id));
      setManualXyz('');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const handleManualRecord = async () => {
    const parsed = parseXyz(manualXyz);
    if (!parsed) {
      setError('Enter three numbers in metres separated by spaces or commas, e.g. 0.183 -0.159 -0.002.');
      return;
    }
    await handleRecord(parsed);
  };

  const handleSkip = async () => {
    if (!activeStep) return;
    setBusy('skip');
    setError(null);
    try {
      const next = await api.skipCalibration({
        markerId: activeStep.id,
        sessionId: session?.sessionId,
      });
      setSession(next);
      setSelectedMarkerId(pickNextMarkerId(next, activeStep.id));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const handleFinish = async () => {
    if (!session?.canFinish) return;
    let cameraAt: Point3D | undefined;
    if (cameraAtInput.trim()) {
      const parsed = parseXyz(cameraAtInput);
      if (!parsed) {
        setError('Camera position must be three numbers in metres (x y z), or leave it blank.');
        return;
      }
      cameraAt = parsed;
    }
    setBusy('finish');
    setError(null);
    try {
      const result = await api.finishCalibration({
        ...(cameraAt ? { cameraAt } : {}),
        updateTeach: true,
        sessionId: session.sessionId,
      });
      setFinishResult(result);
      setPhase('summary');
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{children}</DialogTrigger>
      <DialogContent className="max-w-2xl">
        <DialogTitle className="flex items-center gap-2">
          <HugeiconsIcon icon={Wrench01Icon} strokeWidth={2} size={18} />
          Interactive calibration
          {isDemo && (
            <span className="rounded-full border bg-accent px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
              Demo simulation
            </span>
          )}
        </DialogTitle>
        <DialogDescription>
          {phase === 'start' &&
            (isDemo
              ? 'Preview the full marker-touch calibration flow using simulated board and piece coordinates.'
              : 'Look at the board markers with the camera, then jog the gripper with your gamepad or Kinova Web App to touch each marker.')}
          {phase === 'stepping' &&
            'Touch at least 4 board markers (corners first), then optionally touch 2–4 standing piece tops to fit camera height correction.'}
          {phase === 'summary' && 'Calibration fit complete and saved.'}
        </DialogDescription>

        {error && (
          <div role="alert" className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
            <HugeiconsIcon icon={AlertCircleIcon} strokeWidth={2} size={18} className="mt-0.5 shrink-0 text-amber-500" />
            <p className="min-w-0 flex-1">{error}</p>
          </div>
        )}

        {phase === 'start' && (
          <div className="mt-5 flex flex-col gap-4">
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl border bg-background/60 p-3">
                <div className="text-muted-foreground">Arm service (/get_tool)</div>
                <div className="mt-1 flex items-center gap-1.5 font-medium">
                  {isDemo || api.status.arm ? (
                    <>
                      <CheckmarkCircle02 size={15} className="text-emerald-500" />
                      {isDemo ? 'Simulated arm ready' : 'Connected'}
                    </>
                  ) : (
                    <>
                      <HugeiconsIcon icon={AlertCircleIcon} size={15} className="text-amber-500" />
                      Not detected (manual XYZ still works)
                    </>
                  )}
                </div>
              </div>
              <div className="rounded-xl border bg-background/60 p-3">
                <div className="text-muted-foreground">Camera vision</div>
                <div className="mt-1 flex items-center gap-1.5 font-medium">
                  {isDemo || api.status.camera ? (
                    <>
                      <CheckmarkCircle02 size={15} className="text-emerald-500" />
                      {isDemo ? 'Simulated markers ready' : 'Camera stream up'}
                    </>
                  ) : (
                    <>
                      <HugeiconsIcon icon={AlertCircleIcon} size={15} className="text-amber-500" />
                      Check camera / view override below
                    </>
                  )}
                </div>
              </div>
            </div>

            <ol className="flex flex-col gap-2 rounded-xl border bg-card/40 p-4 text-sm">
              <li className="flex gap-2.5">
                <span className="font-mono text-xs font-semibold text-muted-foreground">1.</span>
                <span>Clear the 3×3 board so all square and corner ArUco markers are flat and visible.</span>
              </li>
              <li className="flex gap-2.5">
                <span className="font-mono text-xs font-semibold text-muted-foreground">2.</span>
                <span>Stand 2–4 spare X/O pieces upright beside the board in view (spread apart) for height calibration.</span>
              </li>
              <li className="flex gap-2.5">
                <span className="font-mono text-xs font-semibold text-muted-foreground">3.</span>
                <span>Keep a hand near the e-stop and do not move the camera or board after pressing Start.</span>
              </li>
            </ol>

            <Accordion type="single" collapsible className="rounded-xl border px-3">
              <AccordionItem value="override">
                <AccordionTrigger className="py-2.5 text-xs text-muted-foreground hover:text-foreground">
                  Camera / view override (optional)
                </AccordionTrigger>
                <AccordionContent className="flex flex-col gap-3 pb-3">
                  <div>
                    <Label htmlFor="cal-camera" className="mb-1 text-xs text-muted-foreground">
                      Camera device index or stream URL
                    </Label>
                    <Input
                      id="cal-camera"
                      value={cameraOverride}
                      onChange={(e) => setCameraOverride(e.target.value)}
                      placeholder="Leave blank to use bridge default (e.g. 0 or http://172.19.16.1:8765/video)"
                      spellCheck={false}
                    />
                  </div>
                  <div>
                    <Label htmlFor="cal-view" className="mb-1 text-xs text-muted-foreground">
                      Saved camera view YAML
                    </Label>
                    <Input
                      id="cal-view"
                      value={viewOverride}
                      onChange={(e) => setViewOverride(e.target.value)}
                      placeholder="Optional path, e.g. view.yaml"
                      spellCheck={false}
                    />
                  </div>
                  <div className="pt-1">
                    <p className="mb-1.5 text-xs text-muted-foreground">Prefer running calibration in the terminal instead?</p>
                    <Command>python3 tools/check_markers.py calibrate</Command>
                  </div>
                </AccordionContent>
              </AccordionItem>
            </Accordion>

            <div className="mt-1 flex justify-end gap-3">
              <Button type="button" className={accentButton} onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button type="button" className={primaryButton} disabled={busy !== null} onClick={() => void handleStart()}>
                {busy === 'start' ? (
                  <>
                    <Loading03 size={16} animate loop />
                    Detecting markers…
                  </>
                ) : (
                  'Start calibration'
                )}
              </Button>
            </div>
          </div>
        )}

        {phase === 'stepping' && session && (
          <div className="mt-5 flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="inline-flex items-center gap-2 font-medium">
                  <span
                    className={cn(
                      'rounded-full px-2 py-0.5 text-[11px] font-medium',
                      session.recordedBoard < session.minBoard
                        ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
                        : 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400',
                    )}
                  >
                    {session.recordedBoard < session.minBoard
                      ? `Board markers (${session.recordedBoard}/${session.minBoard} min)`
                      : `Piece tops optional (${session.recordedPieces}/${session.pieceCount})`}
                  </span>
                  <span className="text-muted-foreground">
                    {session.recordedBoard}/{session.boardCount} board · {session.recordedPieces}/{session.pieceCount} pieces
                  </span>
                </span>
                <span className="tabular-nums text-muted-foreground">{progressPercent}% visited</span>
              </div>
              <Progress value={progressPercent} className="h-2" />
            </div>

            <div className="flex flex-col gap-2.5">
              <div>
                <div className="mb-1.5 text-xs font-medium text-muted-foreground">
                  Board markers (min {session.minBoard} required)
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {boardSteps.map((step) => (
                    <MarkerPill
                      key={step.id}
                      step={step}
                      active={activeStep?.id === step.id}
                      onSelect={() => setSelectedMarkerId(step.id)}
                    />
                  ))}
                </div>
              </div>

              {pieceSteps.length > 0 && (
                <div>
                  <div className="mb-1.5 text-xs font-medium text-muted-foreground">
                    Standing piece tops (optional — 2+ improves camera angle &amp; height)
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {pieceSteps.map((step) => (
                      <MarkerPill
                        key={step.id}
                        step={step}
                        active={activeStep?.id === step.id}
                        onSelect={() => setSelectedMarkerId(step.id)}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>

            {activeStep && (
              <div className="rounded-xl border bg-card/50 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded-md bg-accent px-2 py-0.5 font-mono text-xs font-semibold">
                      Marker #{activeStep.id}
                    </span>
                    <span className="text-sm font-semibold">{activeStep.role}</span>
                  </div>
                  <span className="rounded-full border px-2 py-0.5 text-[11px] text-muted-foreground">
                    {activeStep.kind === 'board'
                      ? activeStep.required
                        ? 'Board · Required'
                        : 'Board · Extra'
                      : `Piece ${activeStep.shape ?? ''} · Optional`}
                  </span>
                </div>

                <p className="mt-2 text-sm text-muted-foreground">
                  {activeStep.kind === 'board'
                    ? `Jog the gripper with your gamepad or Kinova Web App, pointing straight down, until the closed fingertips touch the centre of marker #${activeStep.id} (${activeStep.role}).`
                    : `Jog the gripper until the closed fingertips touch the centre of the ${activeStep.shape ?? ''} marker on top of the standing piece (#${activeStep.id}).`}
                </p>

                {activeStep.status === 'recorded' && activeStep.xyz && (
                  <div className="mt-2.5 inline-flex items-center gap-1.5 rounded-lg bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-600 dark:text-emerald-400">
                    <HugeiconsIcon icon={Tick02Icon} strokeWidth={2.5} size={14} />
                    Recorded at [{formatXyz(activeStep.xyz)}] m
                  </div>
                )}

                <div className="mt-4 flex flex-wrap items-center gap-2.5">
                  <Button
                    type="button"
                    className={primaryButton}
                    disabled={busy !== null}
                    onClick={() => void handleRecord()}
                  >
                    {busy === 'record' ? (
                      <>
                        <Loading03 size={16} animate loop />
                        Reading /get_tool…
                      </>
                    ) : activeStep.status === 'recorded' ? (
                      'Re-record /get_tool'
                    ) : (
                      'Record /get_tool'
                    )}
                  </Button>
                  <Button
                    type="button"
                    className={accentButton}
                    disabled={busy !== null}
                    onClick={() => void handleSkip()}
                  >
                    {busy === 'skip' ? 'Skipping…' : 'Skip'}
                  </Button>
                </div>
              </div>
            )}

            <Accordion type="single" collapsible className="rounded-xl border px-3">
              <AccordionItem value="manual">
                <AccordionTrigger className="py-2 text-xs text-muted-foreground hover:text-foreground">
                  Manual coordinates / camera position fallback
                </AccordionTrigger>
                <AccordionContent className="flex flex-col gap-3 pb-3">
                  <div className="flex flex-col gap-1.5">
                    <Label htmlFor="manual-xyz" className="text-xs text-muted-foreground">
                      Manual x y z for marker #{activeStep?.id ?? '—'} (metres)
                    </Label>
                    <div className="flex gap-2">
                      <Input
                        id="manual-xyz"
                        value={manualXyz}
                        onChange={(e) => setManualXyz(e.target.value)}
                        placeholder="e.g. 0.183 -0.159 -0.002"
                        spellCheck={false}
                      />
                      <Button
                        type="button"
                        className={accentButton}
                        disabled={busy !== null || !activeStep}
                        onClick={() => void handleManualRecord()}
                      >
                        Record XYZ
                      </Button>
                    </div>
                  </div>
                  {session.recordedPieces < 2 && (
                    <div className="flex flex-col gap-1.5">
                      <Label htmlFor="camera-at" className="text-xs text-muted-foreground">
                        Optional rough camera position (x y z in metres) when &lt; 2 pieces are recorded
                      </Label>
                      <Input
                        id="camera-at"
                        value={cameraAtInput}
                        onChange={(e) => setCameraAtInput(e.target.value)}
                        placeholder="e.g. 0.73 -0.065 0.312"
                        spellCheck={false}
                      />
                    </div>
                  )}
                </AccordionContent>
              </AccordionItem>
            </Accordion>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <Button type="button" className={accentButton} disabled={busy !== null} onClick={resetWizard}>
                Start over
              </Button>
              <Button
                type="button"
                className={primaryButton}
                disabled={busy !== null || !session.canFinish}
                onClick={() => void handleFinish()}
              >
                {busy === 'finish' ? (
                  <>
                    <Loading03 size={16} animate loop />
                    Fitting &amp; saving…
                  </>
                ) : session.canFinish ? (
                  'Finish & Save'
                ) : (
                  `Finish & Save (${session.minBoard - session.recordedBoard} more board needed)`
                )}
              </Button>
            </div>
          </div>
        )}

        {phase === 'summary' && finishResult && (
          <div className="mt-5 flex flex-col gap-4">
            <div className="flex items-center gap-2.5 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm">
              <CheckmarkCircle02 size={20} animate className="shrink-0 text-emerald-500" />
              <span>
                Fitted board geometry from your touched markers and updated the active calibration.
              </span>
            </div>

            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl border bg-background/60 p-3">
                <dt className="text-xs text-muted-foreground">Square size</dt>
                <dd className="mt-0.5 font-medium tabular-nums">
                  {(finishResult.summary.squareSize * 100).toFixed(2)} cm ({finishResult.summary.squareSize.toFixed(4)} m)
                </dd>
              </div>
              <div className="rounded-xl border bg-background/60 p-3">
                <dt className="text-xs text-muted-foreground">Table height (Z)</dt>
                <dd className="mt-0.5 font-medium tabular-nums">
                  {(finishResult.summary.tableZ * 1000).toFixed(1)} mm ({finishResult.summary.tableZ.toFixed(4)} m)
                </dd>
              </div>
              {finishResult.summary.tableSpreadMm != null && (
                <div className="rounded-xl border bg-background/60 p-3">
                  <dt className="text-xs text-muted-foreground">Touch height spread</dt>
                  <dd className="mt-0.5 font-medium tabular-nums">{finishResult.summary.tableSpreadMm.toFixed(1)} mm</dd>
                </div>
              )}
              <div className="rounded-xl border bg-background/60 p-3">
                <dt className="text-xs text-muted-foreground">Worst board residual</dt>
                <dd className="mt-0.5 font-medium tabular-nums">
                  {finishResult.summary.worstBoardErrorMm != null
                    ? `${finishResult.summary.worstBoardErrorMm.toFixed(1)} mm`
                    : 'Exact 4-point fit'}
                </dd>
              </div>
              {finishResult.summary.worstSquareOffCentreMm != null && (
                <div className="rounded-xl border bg-background/60 p-3">
                  <dt className="text-xs text-muted-foreground">Max marker off-centre</dt>
                  <dd className="mt-0.5 font-medium tabular-nums">
                    {finishResult.summary.worstSquareOffCentreMm.toFixed(1)} mm
                  </dd>
                </div>
              )}
              <div className="rounded-xl border bg-background/60 p-3">
                <dt className="text-xs text-muted-foreground">Camera estimate</dt>
                <dd className="mt-0.5 font-medium tabular-nums">
                  {finishResult.summary.camera
                    ? `(${finishResult.summary.camera.map((v) => v.toFixed(2)).join(', ')}) m`
                    : 'Not fitted (< 2 piece tops)'}
                </dd>
              </div>
              {(finishResult.summary.xHeight != null || finishResult.summary.oHeight != null) && (
                <div className="col-span-2 rounded-xl border bg-background/60 p-3">
                  <dt className="text-xs text-muted-foreground">Measured piece heights</dt>
                  <dd className="mt-0.5 font-medium tabular-nums">
                    {[
                      finishResult.summary.xHeight != null ? `X: ${(finishResult.summary.xHeight * 100).toFixed(2)} cm` : null,
                      finishResult.summary.oHeight != null ? `O: ${(finishResult.summary.oHeight * 100).toFixed(2)} cm` : null,
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </dd>
                </div>
              )}
            </dl>

            {finishResult.summary.raisedErrorsMm && finishResult.summary.raisedErrorsMm.length > 0 && (
              <div className="rounded-xl border bg-background/60 p-3 text-xs">
                <div className="font-medium text-muted-foreground">Piece top height-correction fit</div>
                <ul className="mt-1.5 flex flex-col gap-1 tabular-nums">
                  {finishResult.summary.raisedErrorsMm.map((item, idx) => (
                    <li key={`${item.shape}-${idx}`}>
                      {item.shape} piece: {item.flatMm.toFixed(0)} mm off flat → {item.fixedMm.toFixed(1)} mm with height correction
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {finishResult.summary.warnings && finishResult.summary.warnings.length > 0 && (
              <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs">
                <div className="font-medium text-amber-600 dark:text-amber-400">Diagnostics</div>
                <ul className="mt-1 list-disc pl-4 text-muted-foreground">
                  {finishResult.summary.warnings.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="mt-1 flex justify-end gap-3">
              <Button type="button" className={accentButton} onClick={resetWizard}>
                Recalibrate again
              </Button>
              <Button
                type="button"
                className={primaryButton}
                onClick={() => {
                  onDone();
                  setOpen(false);
                  resetWizard();
                }}
              >
                Done
              </Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
