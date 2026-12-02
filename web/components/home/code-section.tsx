'use client';

import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { useCodeWriting } from '@animate-ui/react/primitives/code-block';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
import { GradientText } from '@animate-ui/react/primitives/texts/gradient';
import { cn } from 'cn';
import type { ReactNode } from 'react';

import {
  CodeBlock,
  CodeBlockActions,
  CodeBlockContent,
  CodeBlockCopyButton,
  CodeBlockHeader,
  CodeBlockLine,
  CodeBlockTitle,
} from '@/components/ui/code-block';
import { useHighlightedCode } from '@/hooks/use-highlighted-code';

const rise = { fade: true, blur: true, slide: { direction: 'up', offset: 28 }, inView: true } as const;
export const GRADIENT = 'linear-gradient(90deg, var(--muted-foreground) 0%, var(--foreground) 50%, var(--muted-foreground) 100%)';

/**
 * A code block that types itself out when it scrolls into view. Long lines wrap, so it never scrolls
 * sideways, and its height is reserved up front so the page does not jump while it types.
 */
export function Snippet({
  file,
  code,
  language = 'python',
  duration = 6000,
}: {
  file: string;
  code: string;
  language?: string;
  /** how long the typing takes, in milliseconds */
  duration?: number;
}) {
  const written = useCodeWriting<HTMLDivElement>(code, { duration, inView: true, cadence: 'natural' });
  const lines = useHighlightedCode(written.code, language);
  const total = code.replace(/\n$/, '').split('\n').length;
  return (
    <CodeBlock ref={written.ref} className="h-full bg-card/70 backdrop-blur">
      <CodeBlockHeader>
        <CodeBlockTitle>{file}</CodeBlockTitle>
        <CodeBlockActions>
          <CodeBlockCopyButton value={code} />
        </CodeBlockActions>
      </CodeBlockHeader>
      <CodeBlockContent
        writing={written.writing}
        lineNumbers
        wrap
        className="flex-1 overflow-y-hidden text-[13px] md:text-sm"
        style={{ minHeight: `calc(${total}lh + 2.5rem)` }}
      >
        {lines.map((line, index) => (
          <CodeBlockLine key={index}>{line}</CodeBlockLine>
        ))}
      </CodeBlockContent>
    </CodeBlock>
  );
}

export type Note = { title: string; text: string };

/** The heading of a code section: a small label, a headline with a shimmering end, and an intro. */
export function CodeHeading({ label, title, gradient, intro }: { label: string; title: string; gradient: string; intro: string }) {
  return (
    <Effect {...rise} className="flex flex-col items-center text-center">
      <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">{label}</span>
      <h2 className="mt-5 text-4xl font-semibold tracking-tight text-balance md:text-6xl">
        {title} <GradientText text={gradient} gradient={GRADIENT} />
      </h2>
      <p className="mt-5 max-w-[44rem] text-lg text-balance text-muted-foreground">{intro}</p>
    </Effect>
  );
}

/** The notes about a piece of code, in a card. In a row it stretches to the height of the code beside it. */
function Notes({ eyebrow, notes, columns = false }: { eyebrow?: string; notes: Note[]; columns?: boolean }) {
  return (
    <div className="flex h-full flex-col gap-6 rounded-3xl border bg-card/60 p-6 backdrop-blur md:p-8">
      {eyebrow && <div className="text-xs font-medium tracking-wide text-muted-foreground uppercase">{eyebrow}</div>}
      <ul className={cn('flex flex-1 flex-col justify-between gap-6', columns && 'md:flex-row md:gap-8')}>
        {notes.map((note) => (
          <li key={note.title} className={cn('border-l-2 pl-4', columns && 'md:flex-1')}>
            <div className="text-base font-medium">{note.title}</div>
            <p className="mt-1.5 text-[15px] leading-relaxed text-muted-foreground">{note.text}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Code on one side, its notes on the other. Both are the same height. */
export function CodeRow({
  eyebrow,
  notes,
  flip = false,
  children,
}: {
  eyebrow?: string;
  notes: Note[];
  /** notes on the left, code on the right */
  flip?: boolean;
  children: ReactNode;
}) {
  return (
    <div className={cn('grid items-stretch gap-6 lg:grid-cols-[minmax(0,8fr)_minmax(0,5fr)]', flip && 'lg:grid-cols-[minmax(0,5fr)_minmax(0,8fr)]')}>
      <Effect {...rise} zoom={{ initialScale: 0.97 }} className={cn('h-full', flip && 'lg:order-2')}>
        <Tilt maxTilt={1.5} className="h-full">
          <TiltContent className="h-full">{children}</TiltContent>
        </Tilt>
      </Effect>
      <Effect {...rise} className={cn('h-full', flip && 'lg:order-1')}>
        <Notes eyebrow={eyebrow} notes={notes} />
      </Effect>
    </div>
  );
}

/** The notes above the code, in a row, with the code below at the full width. */
export function CodeStack({ eyebrow, notes, children }: { eyebrow?: string; notes: Note[]; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-6">
      <Effect {...rise}>
        <Notes eyebrow={eyebrow} notes={notes} columns />
      </Effect>
      <Effect {...rise} zoom={{ initialScale: 0.97 }}>
        <Tilt maxTilt={1.5}>
          <TiltContent>{children}</TiltContent>
        </Tilt>
      </Effect>
    </div>
  );
}

/** A section: the heading, then its rows. */
export function CodeSection({
  id,
  heading,
  children,
}: {
  id?: string;
  heading: { label: string; title: string; gradient: string; intro: string };
  children: ReactNode;
}) {
  return (
    <section id={id} className="mx-auto mt-36 flex w-full max-w-[1280px] scroll-mt-28 flex-col gap-12 px-5">
      <CodeHeading {...heading} />
      <div className="flex flex-col gap-10">{children}</div>
    </section>
  );
}
