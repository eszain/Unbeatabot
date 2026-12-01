'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { useState, type ReactNode } from 'react';

import { Command } from '@/components/play/command';
import { primaryButton } from '@/components/play/styles';
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@/components/ui/dialog';

const STEPS = [
  {
    title: 'Set the board and camera where you want them',
    text: 'Tape the sheet flat, put the markers on the squares and the camera where it can see the whole board, then do not move any of them.',
  },
  {
    title: 'Let the camera look at the markers (Windows)',
    text: 'In the repository folder on the lab laptop:',
    command: 'python tools/check_markers.py calibrate --save-view view.yaml',
  },
  {
    title: 'Touch the markers with the arm (WSL)',
    text: 'With the arm driver running and a hand on the e-stop, jog the gripper to the centre of each marker it asks for and press Enter:',
    command: 'python3 tools/check_markers.py calibrate --view view.yaml',
  },
  {
    title: 'Rebuild and check',
    text: 'Rebuild the workspace so the new files are used, then press the button below to load them.',
    command: 'colcon build --symlink-install',
  },
];

/** Recalibration runs in the lab's terminal for now: this walks through it, then reloads the saved values. */
export function RecalibrateDialog({ children, onDone }: { children: ReactNode; onDone: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{children}</DialogTrigger>
      <DialogContent>
        <DialogTitle>Recalibrate the robot</DialogTitle>
        <DialogDescription>
          Only needed if the board, the camera or the arm has moved since the last calibration. It takes a few minutes and moves the
          arm by hand, so it runs from the lab laptop&apos;s terminal and this page cannot do it for you yet.
        </DialogDescription>
        <ol className="mt-5 flex flex-col gap-4">
          {STEPS.map((step, i) => (
            <li key={step.title} className="flex gap-3">
              <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-medium">
                {i + 1}
              </span>
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium">{step.title}</div>
                <p className="mt-0.5 text-sm text-muted-foreground">{step.text}</p>
                {step.command && <Command className="mt-2">{step.command}</Command>}
              </div>
            </li>
          ))}
        </ol>
        <div className="mt-6 flex justify-end">
          <Button
            className={primaryButton}
            onClick={() => {
              onDone();
              setOpen(false);
            }}
          >
            I have recalibrated: reload
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
