'use client';

import { GithubIcon, StarIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { motion } from 'motion/react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

import { Logo } from '@/components/site/logo';
import { iconButton, ThemeToggle } from '@/components/site/theme-toggle';
import {
  GitHubStarsButton,
  GitHubStarsButtonIcon,
  GitHubStarsButtonNumber,
  GitHubStarsButtonParticles,
} from '@/registry/buttons/github-stars';
import { gitConfig } from '@/lib/shared';

const LINKS = [
  { title: 'How it works', url: '/#how' },
  { title: 'Docs', url: '/docs' },
  { title: 'Play', url: '/play' },
];

const repoUrl = `https://github.com/${gitConfig.user}/${gitConfig.repo}`;

function Stars({ stars }: { stars: number }) {
  return (
    <GitHubStarsButton
      value={stars}
      asChild
      variant={null}
      size={null}
      className="group inline-flex h-8 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
    >
      <a href={repoUrl} target="_blank" rel="noreferrer noopener" aria-label={`GitHub, ${stars} stars`}>
        <HugeiconsIcon icon={GithubIcon} strokeWidth={2} size={18} className="size-[18px]" />
        <GitHubStarsButtonNumber className="tabular-nums" />
        <GitHubStarsButtonParticles className="text-yellow-500">
          <GitHubStarsButtonIcon
            icon={Star}
            className="size-4 fill-neutral-300 stroke-neutral-300 dark:fill-neutral-700 dark:stroke-neutral-700"
            color="var(--color-yellow-500)"
          />
        </GitHubStarsButtonParticles>
      </a>
    </GitHubStarsButton>
  );
}

function Star(props: Omit<React.ComponentProps<typeof HugeiconsIcon>, 'icon'>) {
  return (
    <HugeiconsIcon
      icon={StarIcon}
      strokeWidth={2}
      {...props}
      className={cn('[&_path]:[stroke:inherit]', props.className)}
    />
  );
}

export function SiteHeader({ stars }: { stars?: number }) {
  const pathname = usePathname();
  return (
    <header className="fixed inset-x-0 top-0 z-[70] h-20 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-full max-w-[1200px] items-center gap-3 px-5">
        <Link href="/" aria-label="Unbeatabot home" className="flex items-center">
          <motion.div initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.5 }}>
            <Logo />
          </motion.div>
        </Link>
        <div className="ml-auto flex items-center gap-1">
          <nav className="mr-1 flex items-center">
            {LINKS.map((link) => (
              <Link
                key={link.url}
                href={link.url}
                className={cn(
                  'inline-flex h-8 items-center rounded-md px-3 text-sm transition-colors hover:text-foreground',
                  pathname === link.url ? 'text-foreground' : 'text-muted-foreground',
                  link.url === '/#how' && 'hidden sm:inline-flex',
                )}
              >
                {link.title}
              </Link>
            ))}
          </nav>
          {stars === undefined ? (
            <a href={repoUrl} rel="noreferrer noopener" target="_blank" aria-label="GitHub" className={iconButton}>
              <HugeiconsIcon icon={GithubIcon} strokeWidth={2} size={18} />
            </a>
          ) : (
            <Stars stars={stars} />
          )}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
