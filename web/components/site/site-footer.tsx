import Link from 'next/link';

import { gitConfig } from '@/lib/shared';

export function SiteFooter() {
  return (
    <footer className="mx-auto mt-24 flex w-full max-w-[1200px] flex-wrap items-center justify-between gap-4 px-5 py-8 text-sm text-muted-foreground">
      <span className="min-w-0">
        An EECS 4421 project. Built with{' '}
        <a href="https://animate-ui.com" className="font-medium text-foreground underline underline-offset-4">
          Animate UI
        </a>
        .
      </span>
      <span className="flex gap-4">
        <Link href="/demonstration" className="hover:text-foreground">
          Demonstration
        </Link>
        <Link href="/docs" className="hover:text-foreground">
          Docs
        </Link>
        <Link href="/play" className="hover:text-foreground">
          Play
        </Link>
        <a href={`https://github.com/${gitConfig.user}/${gitConfig.repo}`} className="hover:text-foreground">
          GitHub
        </a>
      </span>
    </footer>
  );
}
