import type { Metadata } from 'next';

import { ChapterNav, PageHero } from '@/components/demonstration/chapters';
import { Discussion, References } from '@/components/demonstration/discussion';
import { Introduction } from '@/components/demonstration/introduction';
import { Method } from '@/components/demonstration/method';
import { Results } from '@/components/demonstration/results';

export const metadata: Metadata = {
  title: 'Demonstration (detailed)',
  description:
    'The long version of how Unbeatabot was built and how well it works: every change from the proposal, the code and equations, the measurements, and what we learned.',
  alternates: { canonical: '/demo-detailed' },
};

/** The full write-up. The short version people present from lives at /demonstration. */
export default function DemoDetailedPage() {
  return (
    <>
      <PageHero label="Demonstration · detailed" />
      {/* The chapter bar sticks while any chapter is on screen. */}
      <div className="relative mt-16">
        <ChapterNav />
        <Introduction />
        <Method />
        <Results />
        <Discussion />
        <References />
      </div>
    </>
  );
}
