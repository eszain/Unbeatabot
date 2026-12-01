import type { Metadata } from 'next';

import { PlayApp } from '@/components/play/play-app';

export const metadata: Metadata = {
  title: 'Play',
  description: 'Connect to the Unbeatabot robot and play tic-tac-toe against it.',
};

export default function PlayPage() {
  return <PlayApp />;
}
