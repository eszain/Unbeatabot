'use client';

import { Button } from '@animate-ui/react/primitives/buttons/button';
import { Tooltip as TooltipPrimitive } from '@animate-ui/react/primitives/radix-ui';
import { ShimmeringText } from '@animate-ui/react/primitives/texts/shimmering';
import { SlidingNumber } from '@animate-ui/react/primitives/texts/sliding-number';
import { SplittingText } from '@animate-ui/react/primitives/texts/splitting';
import { VolumeHighIcon, VolumeOffIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { AnimatePresence, motion } from 'motion/react';
import { useEffect, useState } from 'react';

import { Board } from '@/components/play/board';
import { accentButton, card, primaryButton } from '@/components/play/styles';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { soundSettings, unlockAudio } from '@/lib/game/sounds';
import { HELP_PHASES, type GameState } from '@/lib/game/types';
import type { GameApi } from '@/lib/game/use-game';
import { useGameSounds } from '@/lib/game/use-game-sounds';
import { Loading03 } from '@/registry/hugeicons/loading-03';

function headline(state: GameState) {
  if (state.state === 'GAME_OVER') {
    return { draw: 'A draw', player: 'You win!', robot: 'The robot wins' }[state.result ?? 'draw'];
  }
  if (HELP_PHASES.includes(state.state)) return 'The robot needs help';
  return { SETUP: 'Getting ready', PLAYER_TURN: 'Your turn', ROBOT_TURN: "The robot's turn" }[state.state as 'SETUP'];
}

const TONE = { player: 'text-emerald-500', robot: 'text-rose-500', draw: 'text-foreground' } as const;

function Score({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border bg-background/60 p-3 text-center">
      <div className="flex justify-center text-3xl font-semibold tabular-nums">
        <SlidingNumber number={value} />
      </div>
      <div className="mt-0.5 text-xs text-muted-foreground">{label}</div>
    </div>
  );
}

export function GameStep({ api, onBack }: { api: GameApi; onBack: () => void }) {
  const { state, mode } = api;
  const [soundOn, setSoundOn] = useState(true);
  const [volume, setVolume] = useState(60);
  useGameSounds(state);

  useEffect(() => {
    soundSettings.enabled = soundOn;
    soundSettings.volume = volume / 100;
  }, [soundOn, volume]);

  const yourTurn = state.state === 'PLAYER_TURN';
  const over = state.state === 'GAME_OVER';
  const helping = HELP_PHASES.includes(state.state);
  const title = headline(state);

  return (
    <div className="grid gap-5 md:grid-cols-[28rem_1fr] md:items-start">
      <div className={cn(card, 'mx-auto flex w-full max-w-[28rem] justify-center md:mx-0 md:max-w-none')}>
        <Board
          board={state.board}
          player={state.player}
          target={state.robot_target}
          interactive={yourTurn}
          onPick={(square) => {
            unlockAudio();
            void api.move(square);
          }}
          result={state.result}
        />
      </div>

      <div className="flex flex-col gap-5">
        <div className={card}>
          <div className="min-h-[5.5rem]">
            <AnimatePresence mode="wait" initial={false}>
              <motion.h2
                key={title + state.result}
                initial={{ opacity: 0, y: 10, filter: 'blur(8px)' }}
                animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
                exit={{ opacity: 0, y: -10, filter: 'blur(8px)' }}
                transition={{ duration: 0.3 }}
                className={cn('text-3xl font-semibold tracking-tight md:text-4xl', over && TONE[state.result ?? 'draw'])}
              >
                {over ? <SplittingText type="chars" text={title} stagger={0.03} /> : title}
              </motion.h2>
            </AnimatePresence>
            <div className="mt-2 text-sm text-muted-foreground">
              {state.state === 'ROBOT_TURN' ? (
                <span className="inline-flex items-center gap-2">
                  <Loading03 size={14} animate loop />
                  <ShimmeringText text={state.message || 'The robot is working.'} />
                </span>
              ) : yourTurn ? (
                `You are ${state.player}. Place your piece on the board, or click a square.`
              ) : (
                state.message
              )}
            </div>
          </div>

          <AnimatePresence>
            {helping && (
              <motion.div
                key="help"
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                className="overflow-hidden"
              >
                <div role="alert" className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm">
                  <p>{state.message}</p>
                  <Button onClick={() => void api.resume()} className={`${primaryButton} mt-3 h-9`}>
                    Resume
                  </Button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <AnimatePresence>
            {over && (
              <motion.div
                key="again"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                transition={{ delay: 0.6 }}
                className="mt-4"
              >
                <Button onClick={() => void api.newGame()} className={primaryButton}>
                  Play again
                </Button>
                <p className="mt-2 text-xs text-muted-foreground">
                  {mode === 'robot' ? 'Clear the board and refill the robot’s pieces first.' : 'The board clears itself.'}
                </p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <Score label={`You (${state.player})`} value={state.score.player} />
          <Score label={`Robot (${state.robot})`} value={state.score.robot} />
          <Score label="Draws" value={state.score.draw} />
        </div>

        <div className={cn(card, 'flex flex-wrap items-center gap-x-6 gap-y-4')}>
          <TooltipPrimitive.Provider>
            <TooltipPrimitive.Root>
              <TooltipPrimitive.Trigger asChild>
                <label className="flex cursor-pointer items-center gap-2.5 text-sm">
                  <Switch
                    checked={soundOn}
                    onCheckedChange={(on) => {
                      unlockAudio();
                      setSoundOn(on);
                    }}
                    aria-label="Sounds"
                  />
                  <HugeiconsIcon icon={soundOn ? VolumeHighIcon : VolumeOffIcon} strokeWidth={2} size={18} />
                  Sounds
                </label>
              </TooltipPrimitive.Trigger>
              <TooltipPrimitive.Content
                sideOffset={8}
                className="z-50 rounded-lg border bg-popover px-3 py-1.5 text-xs text-popover-foreground shadow-md"
              >
                After each turn, and when someone wins or it is a draw
              </TooltipPrimitive.Content>
            </TooltipPrimitive.Root>
          </TooltipPrimitive.Provider>

          <div className="flex min-w-32 flex-1 items-center gap-3">
            <Slider
              value={[volume]}
              onValueChange={([v]) => setVolume(v)}
              max={100}
              step={5}
              disabled={!soundOn}
              aria-label="Volume"
            />
            <span className="w-8 text-right text-xs text-muted-foreground tabular-nums">{volume}</span>
          </div>

          <Button onClick={onBack} className={`${accentButton} h-9`}>
            Connection
          </Button>
        </div>
      </div>
    </div>
  );
}
