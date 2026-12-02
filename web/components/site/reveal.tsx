'use client';

import { Effects } from '@animate-ui/react/primitives/effects/effect';
import { cn } from 'cn';
import type { ReactElement } from 'react';

/** Fade, blur and slide up once in view: how every section's content arrives. */
export const rise = { fade: true, blur: true, slide: { direction: 'up', offset: 28 }, inView: true } as const;

/** A container whose children rise in one after another as it scrolls into view. */
export function Stagger({
  holdDelay,
  className,
  children,
}: {
  holdDelay: number;
  className?: string;
  children: ReactElement | ReactElement[];
}) {
  return (
    // Effects gives its className to every child, so the layout goes on this wrapper instead.
    <div className={cn('[&>*]:w-full', className)}>
      <Effects holdDelay={holdDelay} {...rise}>
        {children}
      </Effects>
    </div>
  );
}
