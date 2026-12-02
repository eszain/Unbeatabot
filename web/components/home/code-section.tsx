'use client';

import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { useCodeWriting } from '@animate-ui/react/primitives/code-block';
import { Tilt, TiltContent } from '@animate-ui/react/primitives/effects/tilt';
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

/** A code block that types itself out when it scrolls into view. */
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
  return (
    <CodeBlock ref={written.ref} className="bg-card/70 backdrop-blur">
      <CodeBlockHeader>
        <CodeBlockTitle>{file}</CodeBlockTitle>
        <CodeBlockActions>
          <CodeBlockCopyButton value={code} />
        </CodeBlockActions>
      </CodeBlockHeader>
      <CodeBlockContent writing={written.writing} lineNumbers className="max-h-[46rem]">
        {lines.map((line, index) => (
          <CodeBlockLine key={index}>{line}</CodeBlockLine>
        ))}
      </CodeBlockContent>
    </CodeBlock>
  );
}

/** A section that explains a piece of the project's code in a few notes, next to the code itself. */
export function CodeSection({
  id,
  label,
  title,
  intro,
  notes,
  flip = false,
  children,
}: {
  id?: string;
  label: string;
  title: ReactNode;
  intro: string;
  notes: { title: string; text: string }[];
  /** put the code on the left */
  flip?: boolean;
  children: ReactNode;
}) {
  return (
    <section id={id} className="mx-auto mt-36 w-full max-w-[1200px] scroll-mt-28 px-5">
      <div className={cn('grid items-start gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]', flip && 'lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]')}>
        <Effect fade blur slide={{ direction: 'up', offset: 28 }} inView className={cn(flip && 'lg:order-2')}>
          <div className="lg:sticky lg:top-28">
            <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
              {label}
            </span>
            <h2 className="mt-5 text-4xl font-semibold tracking-tight text-balance md:text-5xl">{title}</h2>
            <p className="mt-5 text-lg text-balance text-muted-foreground">{intro}</p>
            <ul className="mt-7 flex flex-col gap-4">
              {notes.map((note) => (
                <li key={note.title} className="border-l-2 pl-4">
                  <div className="text-sm font-medium">{note.title}</div>
                  <p className="mt-0.5 text-sm leading-relaxed text-muted-foreground">{note.text}</p>
                </li>
              ))}
            </ul>
          </div>
        </Effect>
        <Effect fade blur zoom={{ initialScale: 0.96 }} inView className={cn('flex flex-col gap-5', flip && 'lg:order-1')}>
          <Tilt maxTilt={2.5}>
            <TiltContent className="flex flex-col gap-5">{children}</TiltContent>
          </Tilt>
        </Effect>
      </div>
    </section>
  );
}
