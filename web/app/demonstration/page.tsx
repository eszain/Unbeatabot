import type { Metadata } from 'next';

import { BriefDiscussion, BriefIntroduction, BriefMethod, BriefReferences, BriefResults } from '@/components/demonstration/brief';
import { ChapterNav, PageHero } from '@/components/demonstration/chapters';

export const metadata: Metadata = {
  title: 'Demonstration',
  description: 'Unbeatabot in a few minutes: the task, what changed from the proposal, how it works, what we measured, and what we learned.',
  alternates: { canonical: '/demonstration' },
};

/** The short version, for presenting. The full write-up is at /demo-detailed. */
export default function DemonstrationPage() {
  return (
    <>
      <PageHero />
      {/* The chapter bar sticks while any chapter is on screen. */}
      <div className="relative mt-16">
        <ChapterNav />
        <BriefIntroduction />
        <BriefMethod />
        <BriefResults />
        <BriefDiscussion />
        <BriefReferences />
      </div>
    </>
  );
}
