// Based on Animate UI's apps/v2/app/layout.tsx (MIT + Commons Clause, see LICENSE-animate-ui.md).
import { RootProvider } from 'fumadocs-ui/provider/next';
import type { Metadata } from 'next';
import { Outfit } from 'next/font/google';

import { Toaster } from '@/components/ui/sonner';
import { GlyphBackground } from '@/registry/backgrounds/glyph';

import './global.css';

export const metadata: Metadata = {
  title: {
    template: '%s - Unbeatabot',
    default: 'Unbeatabot',
  },
  description: 'A Kinova robot arm that plays tic-tac-toe with you and never loses. An EECS 4421 project.',
};

const outfit = Outfit({ subsets: ['latin'] });

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <html lang="en" className={`${outfit.className} scroll-smooth`} data-scroll-behavior="smooth" suppressHydrationWarning>
      <body className="flex min-h-screen flex-col overflow-x-clip">
        <GlyphBackground
          aria-hidden="true"
          interactive={false}
          className="pointer-events-none fixed inset-0 -z-10 text-neutral-900 opacity-70 dark:text-white dark:opacity-60"
        />
        <RootProvider search={{ enabled: false }}>
          {children}
          <Toaster position="top-center" />
        </RootProvider>
      </body>
    </html>
  );
}
