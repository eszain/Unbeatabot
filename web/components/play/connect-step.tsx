'use client';

import { AnimateIcon } from '@animate-ui/react/icons';
import { Button } from '@animate-ui/react/primitives/buttons/button';
import { AlertCircleIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { AnimatePresence, motion } from 'motion/react';
import { useState } from 'react';

import { Board } from '@/components/play/board';
import { Command } from '@/components/play/command';
import { accentButton, card, primaryButton } from '@/components/play/styles';
import { Input } from '@/components/ui/base-ui/input';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { unlockAudio } from '@/lib/game/sounds';
import type { GameApi, Mode } from '@/lib/game/use-game';
import { defaultBridgeUrl } from '@/lib/shared';
import { CheckmarkCircle02 } from '@/registry/hugeicons/checkmark-circle-02';
import { Clapperboard } from '@/registry/hugeicons/clapperboard';
import { Loading03 } from '@/registry/hugeicons/loading-03';
import { Sent } from '@/registry/hugeicons/sent';
import { Settings02 } from '@/registry/hugeicons/settings-02';
import { Sparkles } from '@/registry/hugeicons/sparkles';

type RowState = 'idle' | 'pending' | 'ok' | 'missing';

const LAUNCH =
  'ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers camera:=http://172.19.16.1:8765/video web:=true';

function Row({
  Icon,
  title,
  detail,
  state,
}: {
  Icon: typeof Sent;
  title: string;
  detail: string;
  state: RowState;
}) {
  return (
    <li className="flex items-center gap-3 rounded-xl border bg-background/60 p-3">
      <AnimateIcon animate={state === 'pending'} loop animateOnHover>
        <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent text-muted-foreground">
          <Icon size={20} />
        </span>
      </AnimateIcon>
      <div className="min-w-0 flex-1">
        <div className="text-sm font-medium">{title}</div>
        <div className="truncate text-xs text-muted-foreground">{detail}</div>
      </div>
      <span
        className={cn(
          'flex size-6 shrink-0 items-center justify-center',
          state === 'ok' && 'text-emerald-500',
          state === 'missing' && 'text-amber-500',
          (state === 'idle' || state === 'pending') && 'text-muted-foreground',
        )}
        role="img"
        aria-label={{ idle: 'not checked', pending: 'checking', ok: 'connected', missing: 'not found' }[state]}
      >
        {state === 'ok' && <CheckmarkCircle02 size={22} animate />}
        {state === 'pending' && <Loading03 size={20} animate loop />}
        {state === 'missing' && <HugeiconsIcon icon={AlertCircleIcon} strokeWidth={2} size={22} />}
      </span>
    </li>
  );
}

export function ConnectStep({ api, onContinue }: { api: GameApi; onContinue: () => void }) {
  const [mode, setMode] = useState<Mode>('demo');
  const [url, setUrl] = useState(defaultBridgeUrl);
  const { connection, status, error } = api;
  const connected = connection === 'connected';
  const connecting = connection === 'connecting';
  const ready = connected && status.game && status.arm;

  const live = (found: boolean, missing: RowState = 'missing'): RowState =>
    connected ? (found ? 'ok' : missing) : connecting ? 'pending' : 'idle';

  const connect = () => {
    unlockAudio();
    void api.connect(mode, url);
  };

  return (
    <div className="grid gap-5 md:grid-cols-[1fr_1.1fr]">
      <div className={card}>
        <h2 className="text-xl font-semibold">Connect to the robot</h2>
        <p className="mt-1.5 text-sm text-muted-foreground">
          Your laptop talks to the arm and the camera through a small bridge program running in the lab.
        </p>

        <RadioGroup value={mode} onValueChange={(value) => setMode(value as Mode)} className="mt-5 gap-3">
          {(
            [
              ['robot', 'Real robot', 'Connect to the bridge in the lab.'],
              ['demo', 'Demo', 'A pretend robot, no hardware. Same rules and sounds.'],
            ] as const
          ).map(([value, title, text]) => (
            <Label
              key={value}
              htmlFor={`mode-${value}`}
              className={cn(
                'flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition-colors hover:bg-accent/40',
                mode === value && 'border-foreground/30 bg-accent/50',
              )}
            >
              <RadioGroupItem value={value} id={`mode-${value}`} className="mt-0.5" />
              <span>
                <span className="block text-sm font-medium">{title}</span>
                <span className="block text-xs font-normal text-muted-foreground">{text}</span>
              </span>
            </Label>
          ))}
        </RadioGroup>

        <AnimatePresence initial={false}>
          {mode === 'robot' && (
            <motion.div
              key="url"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="pt-4">
                <Label htmlFor="bridge-url" className="mb-1.5 text-xs text-muted-foreground">
                  Bridge address
                </Label>
                <Input id="bridge-url" value={url} onChange={(e) => setUrl(e.target.value)} spellCheck={false} />
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="mt-5 flex flex-wrap gap-3">
          <Button onClick={connect} disabled={connecting} className={primaryButton}>
            {connecting ? (
              <>
                <Loading03 size={16} animate loop />
                Connecting
              </>
            ) : connected ? (
              'Reconnect'
            ) : (
              'Connect'
            )}
          </Button>
          <Button onClick={onContinue} disabled={!ready} className={accentButton}>
            Continue
          </Button>
        </div>
      </div>

      <div className={card}>
        <h2 className="text-xl font-semibold">Status</h2>
        <ul className="mt-4 flex flex-col gap-2.5">
          <Row
            Icon={Sent}
            title="Bridge"
            detail={
              connected ? (mode === 'demo' ? 'Demo mode' : url) : connection === 'failed' ? 'Not reachable' : 'Not connected yet'
            }
            state={connection === 'failed' ? 'missing' : connected ? 'ok' : connecting ? 'pending' : 'idle'}
          />
          <Row Icon={Sparkles} title="Game manager" detail="Plays the game and decides the robot's moves" state={live(status.game)} />
          <Row Icon={Settings02} title="Robot arm" detail="Picks up and places the robot's pieces" state={live(status.arm)} />
          <Row
            Icon={Clapperboard}
            title="Camera"
            detail={status.camera ? 'Reading the board' : 'Not detected: you can still click squares to play'}
            state={live(status.camera)}
          />
        </ul>

        <AnimatePresence>
          {connected && status.seen && (
            <motion.div
              key="seen"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="mt-4 flex items-center gap-4 rounded-xl border bg-background/60 p-3"
            >
              <Board board={status.seen.replace(/\?/g, ' ')} className="w-24 shrink-0" />
              <p className="text-xs text-muted-foreground">What the camera sees on the board right now.</p>
            </motion.div>
          )}
        </AnimatePresence>

        <AnimatePresence>
          {error && (
            <motion.div
              key="error"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              role="alert"
              className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-sm"
            >
              <p>{error}</p>
              {mode === 'robot' && (
                <div className="mt-3 flex flex-col gap-2">
                  <p className="text-xs text-muted-foreground">Start everything in the lab, then connect again:</p>
                  <Command>{LAUNCH}</Command>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {connected && !status.game && mode === 'robot' && (
          <div className="mt-4 flex flex-col gap-2 text-sm">
            <p className="text-muted-foreground">The bridge is up but the game manager is not running. Start it:</p>
            <Command>{LAUNCH}</Command>
          </div>
        )}
      </div>
    </div>
  );
}
