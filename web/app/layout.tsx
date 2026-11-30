// Root layout from Animate UI's apps/v2/app/layout.tsx (MIT + Commons Clause, see LICENSE-animate-ui.md),
// without the docs site's content source, search dialog and changelog script.
import { RootProvider } from 'fumadocs-ui/provider/next';
import type { Metadata } from 'next';
import { Outfit } from 'next/font/google';

import { Toaster } from '@/components/ui/sonner';
import { siteIcons } from '@/lib/vue';

import './global.css';

export const metadata: Metadata = {
  title: {
    template: '%s - Animate UI',
    default: 'Animate UI - Animated primitives for React',
  },
  description:
    'Animated drop-in primitives for Radix UI, Base UI and React Aria, built with Motion. Swap the import and your shadcn/ui components animate.',
  icons: siteIcons(),
};

const outfit = Outfit({ subsets: ['latin'] });

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <html lang="en" className={outfit.className} suppressHydrationWarning>
      <body className="flex min-h-screen flex-col">
        <RootProvider search={{ enabled: false }}>
          {children}
          <Toaster position="top-center" />
        </RootProvider>
      </body>
    </html>
  );
}
