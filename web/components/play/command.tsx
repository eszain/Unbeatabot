'use client';

import { Copy01Icon, Tick02Icon } from '@hugeicons/core-free-icons';
import { CopyButton, CopyButtonIcon } from '@animate-ui/react/primitives/buttons/copy';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';

/** A shell command with a copy button. */
export function Command({ children, className }: { children: string; className?: string }) {
  return (
    <div className={cn('relative rounded-xl bg-accent p-1', className)}>
      <div className="flex min-h-10 items-center gap-3 rounded-lg bg-background py-2 pr-12 pl-4 font-mono text-[13px]">
        <span className="text-muted-foreground select-none">$</span>
        <span className="break-words">{children}</span>
      </div>
      <CopyButton
        content={children}
        aria-label="Copy the command"
        className="absolute top-1/2 right-2.5 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
      >
        <CopyButtonIcon
          icon={<HugeiconsIcon icon={Copy01Icon} strokeWidth={2} size={16} />}
          copiedIcon={<HugeiconsIcon icon={Tick02Icon} strokeWidth={2} size={16} />}
        />
      </CopyButton>
    </div>
  );
}
