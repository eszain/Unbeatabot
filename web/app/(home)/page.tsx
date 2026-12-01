import type { Metadata } from 'next';

import { GoodToKnow } from '@/components/home/good-to-know';
import { Hero } from '@/components/home/hero';
import { FinalCta, Overview, TheArm, TheBrain, TheEyes, TheGame, TurnByTurn } from '@/components/home/sections';
import { appName, tagline } from '@/lib/shared';

const description =
  'A Kinova robot arm that plays tic-tac-toe with you and never loses. A camera reads the board, the arm places its own pieces. An EECS 4421 project.';

export const metadata: Metadata = {
  title: { absolute: `${appName}: ${tagline}` },
  description,
  alternates: { canonical: '/' },
};

export default function HomePage() {
  return (
    <>
      <Hero />
      <Overview />
      <TheGame />
      <TheBrain />
      <TheEyes />
      <TheArm />
      <TurnByTurn />
      <GoodToKnow />
      <FinalCta />
    </>
  );
}
