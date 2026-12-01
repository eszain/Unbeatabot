'use client';

import {
  Tabs,
  TabsContent,
  TabsContents,
  TabsHighlight,
  TabsHighlightItem,
  TabsList,
  TabsTrigger,
} from '@animate-ui/react/primitives/tabs';
import { useState } from 'react';

import { CalibrateStep } from '@/components/play/calibrate-step';
import { ConnectStep } from '@/components/play/connect-step';
import { GameStep } from '@/components/play/game-step';
import { useGame } from '@/lib/game/use-game';

const STEPS = [
  { id: 'connect', title: 'Connect' },
  { id: 'calibrate', title: 'Calibration' },
  { id: 'play', title: 'Play' },
] as const;

type Step = (typeof STEPS)[number]['id'];

export function PlayApp() {
  const api = useGame();
  const [step, setStep] = useState<Step>('connect');
  const connected = api.connection === 'connected';
  // you can go back to any step you have reached, but never ahead of the connection
  const reached = !connected ? 0 : step === 'connect' ? 0 : step === 'calibrate' ? 1 : 2;

  return (
    <div className="mx-auto w-full max-w-[1000px] px-5 pt-32 md:pt-36">
      <h1 className="text-center text-4xl font-semibold tracking-tight md:text-5xl">Play Unbeatabot</h1>
      <p className="mx-auto mt-3 max-w-[32rem] text-center text-base text-balance text-muted-foreground">
        Connect, check the calibration, then play. You are X and you go first.
      </p>

      <Tabs value={step} onValueChange={(value) => setStep(value as Step)} className="mt-9 flex w-full flex-col items-center gap-6">
        <TabsHighlight className="absolute inset-0 z-0 rounded-lg bg-accent">
          <TabsList aria-label="Steps" className="inline-flex items-center gap-1 text-sm">
            {STEPS.map(({ id, title }, i) => (
              <TabsHighlightItem key={id} value={id}>
                <TabsTrigger
                  value={id}
                  disabled={i > reached && id !== step}
                  className="relative z-10 rounded-md px-3.5 py-1.5 text-muted-foreground transition-colors duration-300 hover:text-foreground disabled:opacity-40 data-[state=active]:text-foreground"
                >
                  <span className="mr-1.5 tabular-nums opacity-60">{i + 1}</span>
                  {title}
                </TabsTrigger>
              </TabsHighlightItem>
            ))}
          </TabsList>
        </TabsHighlight>

        <TabsContents className="w-full">
          <TabsContent value="connect" className="py-1">
            <ConnectStep api={api} onContinue={() => setStep('calibrate')} />
          </TabsContent>
          <TabsContent value="calibrate" className="py-1">
            <CalibrateStep api={api} onContinue={() => setStep('play')} />
          </TabsContent>
          <TabsContent value="play" className="py-1">
            <GameStep api={api} onBack={() => setStep('connect')} />
          </TabsContent>
        </TabsContents>
      </Tabs>
    </div>
  );
}
