'use client';

import { GithubIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { motion } from 'motion/react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

import { FullLogo, LOGO_GLIDE, useIntroPlaying } from '@/components/home/intro';
import { iconButton, ThemeToggle } from '@/components/site/theme-toggle';
import { gitConfig } from '@/lib/shared';

/** The sections of the home page, in order, then the docs. */
const LINKS = [
  { title: 'Overview', url: '/#how', section: true },
  { title: 'Game', url: '/#game', section: true },
  { title: 'Brain', url: '/#brain', section: true },
  { title: 'Camera', url: '/#camera', section: true },
  { title: 'Arm', url: '/#robot', section: true },
  { title: 'Reach', url: '/#reach', section: true },
  { title: 'Moves', url: '/#moves', section: true },
  { title: 'FAQ', url: '/#faq', section: true },
  { title: 'Docs', url: '/docs', section: false },
];

const repoUrl = `https://github.com/${gitConfig.user}/${gitConfig.repo}`;

export function SiteHeader() {
  const pathname = usePathname();
  const playing = useIntroPlaying();
  return (
    <header className="fixed inset-x-0 top-0 z-[70] h-20 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-full max-w-[1200px] items-center gap-3 px-5">
        <Link href="/" aria-label="Unbeatabot home" className="flex items-center">
          {!playing && (
            <motion.div layoutId="home-logo" transition={{ layout: LOGO_GLIDE }} className="w-[150px] text-foreground">
              <FullLogo />
            </motion.div>
          )}
        </Link>
        <motion.div
          className="ml-auto flex items-center gap-1"
          initial={false}
          animate={playing ? { opacity: 0, x: 24 } : { opacity: 1, x: 0 }}
          transition={{ duration: 0.6, delay: 0.25 }}
        >
          <nav className="mr-1 flex items-center">
            {LINKS.map((link) => (
              <Link
                key={link.url}
                href={link.url}
                className={cn(
                  'inline-flex h-8 items-center rounded-md px-2.5 text-sm transition-colors hover:text-foreground',
                  pathname === link.url ? 'text-foreground' : 'text-muted-foreground',
                  link.section && 'hidden lg:inline-flex',
                )}
              >
                {link.title}
              </Link>
            ))}
          </nav>
          <a href={repoUrl} rel="noreferrer noopener" target="_blank" aria-label="GitHub" className={iconButton}>
            <HugeiconsIcon icon={GithubIcon} strokeWidth={2} size={18} />
          </a>
          <ThemeToggle />
        </motion.div>
      </div>
    </header>
  );
}
