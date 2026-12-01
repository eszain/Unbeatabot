'use client';

import { Moon02Icon, SunMediumIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { useTheme } from 'next-themes';
import { useSyncExternalStore } from 'react';

import {
  ThemeTogglerButton,
  ThemeTogglerButtonIcon,
  type Resolved,
  type ThemeSelection,
} from '@/registry/buttons/theme-toggler';

export const iconButton =
  'inline-flex size-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground';

const subscribeNever = () => () => {};

export function ThemeToggle({ className }: { className?: string }) {
  const { theme, resolvedTheme, setTheme } = useTheme();
  const hydrated = useSyncExternalStore(
    subscribeNever,
    () => true,
    () => false,
  );

  if (!hydrated)
    return (
      <button type="button" aria-label="Toggle theme" className={cn(iconButton, className)}>
        <HugeiconsIcon icon={SunMediumIcon} strokeWidth={2} size={18} className="dark:hidden" />
        <HugeiconsIcon icon={Moon02Icon} strokeWidth={2} size={18} className="hidden dark:block" />
      </button>
    );

  return (
    <ThemeTogglerButton
      theme={(theme ?? 'system') as ThemeSelection}
      resolvedTheme={(resolvedTheme ?? 'light') as Resolved}
      setTheme={setTheme}
      modes={['light', 'dark']}
      aria-label="Toggle theme"
      variant={null}
      size={null}
      className={cn(iconButton, className)}
    >
      <ThemeTogglerButtonIcon
        light={<HugeiconsIcon icon={SunMediumIcon} strokeWidth={2} size={18} className="size-[18px]" />}
        dark={<HugeiconsIcon icon={Moon02Icon} strokeWidth={2} size={18} className="size-[18px]" />}
      />
    </ThemeTogglerButton>
  );
}
