import type { Metadata } from 'next';

import { GoodToKnow } from '@/components/home/good-to-know';
import { Hero } from '@/components/home/hero';
import { MovesSection, ReachSection } from '@/components/home/kinematics';
import { Orbit } from '@/components/home/orbit';
import { CameraReads, FinalCta, GameLogic, RobotDecides, TheBrain } from '@/components/home/sections';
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
      <Orbit />
      <GameLogic />
      <TheBrain />
      <CameraReads />
      <RobotDecides />
      <ReachSection />
      <MovesSection />
      <GoodToKnow />
      <FinalCta />
    </>
  );
}
