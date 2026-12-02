'use client';

import { Highlight, HighlightItem } from '@animate-ui/react/primitives/effects/highlight';
import { ScrollProgress, ScrollProgressProvider } from '@animate-ui/react/primitives/scroll-progress';
import { GradientText } from '@animate-ui/react/primitives/texts/gradient';
import { RollingText } from '@animate-ui/react/primitives/texts/rolling';
import { ShimmeringText } from '@animate-ui/react/primitives/texts/shimmering';
import { SplittingText } from '@animate-ui/react/primitives/texts/splitting';
import { cn } from 'cn';
import { motion } from 'motion/react';
import { useEffect, useRef, useState, type ReactNode } from 'react';

import { Stagger } from '@/components/site/reveal';
import { GRADIENT } from '@/lib/shared';

export const CHAPTERS = [
  { id: 'introduction', title: 'Introduction' },
  { id: 'method', title: 'Method' },
  { id: 'results', title: 'Results' },
  { id: 'discussion', title: 'Discussion' },
  { id: 'references', title: 'References' },
] as const;

/** The chapter being read: the last one whose top has passed 40% of the way down the screen. */
function useCurrentChapter() {
  const [current, setCurrent] = useState<string>(CHAPTERS[0].id);
  useEffect(() => {
    const update = () => {
      let found: string = CHAPTERS[0].id;
      for (const { id } of CHAPTERS) {
        const top = document.getElementById(id)?.getBoundingClientRect().top;
        if (top !== undefined && top < window.innerHeight * 0.4) found = id;
      }
      setCurrent(found);
    };
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
    };
  }, []);
  return current;
}

/** The chapters in a bar under the header. A pill follows the chapter being read, and a line fills as the page scrolls. */
export function ChapterNav() {
  const current = useCurrentChapter();
  const list = useRef<HTMLOListElement>(null);
  // On a phone the bar scrolls sideways: keep the current chapter in the middle of it.
  useEffect(() => {
    const ol = list.current;
    const li = ol?.querySelector('[aria-current]')?.closest('li');
    if (!ol || !li) return;
    const a = ol.getBoundingClientRect();
    const b = li.getBoundingClientRect();
    ol.scrollBy({ left: b.left - a.left - (a.width - b.width) / 2, behavior: 'smooth' });
  }, [current]);
  return (
    <div className="sticky top-20 z-40 flex justify-center px-5">
      <nav aria-label="Chapters" className="relative max-w-full overflow-hidden rounded-full border bg-background/80 p-1 shadow-sm backdrop-blur-md">
        <ol ref={list} className="flex overflow-x-auto [scrollbar-width:none]">
          <Highlight value={current} controlledItems className="inset-0 rounded-full bg-accent">
            {CHAPTERS.map((chapter, i) => (
              <HighlightItem key={chapter.id} value={chapter.id} as="li">
                <a
                  href={`#${chapter.id}`}
                  aria-current={current === chapter.id ? 'location' : undefined}
                  className={cn(
                    'flex items-center gap-1.5 rounded-full px-3 py-1.5 text-sm whitespace-nowrap transition-colors md:px-4',
                    current === chapter.id ? 'text-foreground' : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <span className="font-mono text-[11px] opacity-60">0{i + 1}</span>
                  {chapter.title}
                </a>
              </HighlightItem>
            ))}
          </Highlight>
        </ol>
        <ScrollProgressProvider global>
          <ScrollProgress className="absolute bottom-0 left-0 h-0.5 bg-foreground/60" />
        </ScrollProgressProvider>
      </nav>
    </div>
  );
}

/** The top of the page: what it is, before the chapter bar takes over. */
export function PageHero({ label = 'Demonstration' }: { label?: string }) {
  return (
    <section className="mx-auto flex w-full max-w-[1000px] flex-col items-center px-5 pt-36 text-center md:pt-44">
      <Stagger holdDelay={110} className="flex flex-col items-center">
        <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium tracking-wide uppercase">
          <ShimmeringText text={label} duration={1.4} color="var(--muted-foreground)" shimmeringColor="var(--foreground)" />
        </span>
        <h1 className="mt-6 text-5xl font-semibold tracking-tight text-balance md:text-7xl">
          How we built a robot that <GradientText text="never loses" gradient={GRADIENT} />
        </h1>
        <p className="mx-auto mt-6 max-w-[42rem] text-lg text-balance text-muted-foreground md:text-xl">
          What we set out to do and what changed from our proposal, how each part works, what we measured on the real arm,
          and what we learned.
        </p>
      </Stagger>
    </section>
  );
}

/** A chapter. Its number rolls in, its name splits in letter by letter, then a rule draws under them. */
export function Chapter({ index, summary, children }: { index: number; summary: ReactNode; children: ReactNode }) {
  const { id, title } = CHAPTERS[index]!;
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-32">
      {/* clip: the title's letters start 150px to the right, which would widen the page on phones */}
      <header className="mx-auto mt-40 w-full max-w-[1200px] overflow-x-clip px-5">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-2">
          <RollingText
            text={`0${index + 1}`}
            inView
            className="font-mono text-6xl leading-none font-semibold tracking-tighter text-muted-foreground/40 md:text-8xl"
          />
          <h2 id={`${id}-title`} className="text-5xl leading-none font-semibold tracking-tight md:text-7xl">
            <SplittingText text={title} type="chars" inView stagger={0.035} />
          </h2>
        </div>
        <motion.div
          aria-hidden="true"
          className="mt-7 h-px origin-left bg-border"
          initial={{ scaleX: 0 }}
          whileInView={{ scaleX: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 1.1, ease: 'easeInOut' }}
        />
        <p className="mt-6 max-w-[50rem] text-xl leading-relaxed text-balance text-muted-foreground">{summary}</p>
      </header>
      {children}
    </section>
  );
}

/** A heading inside a chapter, for the parts that are not code sections. */
export function Part({ id, label, title, intro, children }: { id: string; label: string; title: ReactNode; intro?: ReactNode; children: ReactNode }) {
  return (
    <div id={id} className="mx-auto mt-24 w-full max-w-[1200px] scroll-mt-36 px-5">
      <div className="text-xs font-medium tracking-wide text-muted-foreground uppercase">{label}</div>
      <h3 className="mt-3 text-3xl font-semibold tracking-tight text-balance md:text-4xl">{title}</h3>
      {intro && <p className="mt-4 max-w-[46rem] text-lg leading-relaxed text-muted-foreground">{intro}</p>}
      <div className="mt-10">{children}</div>
    </div>
  );
}
