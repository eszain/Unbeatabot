'use client';

import {
  ArrowDown01Icon,
  ArrowLeft02Icon,
  ArrowRight02Icon,
  Copy01Icon,
  GithubIcon,
  Tick02Icon,
} from '@hugeicons/core-free-icons';
import { DropdownMenu } from '@animate-ui/react/primitives/radix-ui';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import Link from 'next/link';
import { useState, type ReactNode } from 'react';

import { IconSwap } from './icon-swap';

const button =
  'inline-flex h-8 items-center justify-center gap-1.5 bg-accent text-sm text-accent-foreground transition-colors hover:bg-accent/70';

export function CopyPage({
  markdown,
  githubUrl,
}: {
  markdown: string;
  githubUrl: string;
}) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    await navigator.clipboard.writeText(markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const items: { title: string; href: string; icon: ReactNode }[] = [
    {
      title: 'View source on GitHub',
      href: githubUrl,
      icon: <HugeiconsIcon icon={GithubIcon} strokeWidth={2} size={14} />,
    },
  ];

  return (
    <div className="flex items-center">
      <button
        type="button"
        onClick={copy}
        className={cn(button, 'rounded-l-md pr-3 pl-2.5')}
      >
        <IconSwap
          active={copied}
          icon={Copy01Icon}
          activeIcon={Tick02Icon}
          size={14}
        />
        Copy page
      </button>
      <DropdownMenu.Root modal={false}>
        <DropdownMenu.Trigger
          aria-label="More page actions"
          className={cn(button, 'w-8 rounded-r-md border-l border-background')}
        >
          <HugeiconsIcon icon={ArrowDown01Icon} strokeWidth={2} size={14} />
        </DropdownMenu.Trigger>
        <DropdownMenu.Portal>
          <DropdownMenu.Content
            align="end"
            sideOffset={6}
            className="z-50 flex w-48 origin-(--radix-dropdown-menu-content-transform-origin) flex-col rounded-xl border bg-popover p-1 text-sm text-popover-foreground shadow-md"
          >
            {items.map((item) => (
              <DropdownMenu.Item key={item.title} asChild>
                <a
                  href={item.href}
                  target="_blank"
                  rel="noreferrer noopener"
                  className="flex items-center gap-2 rounded-[9px] px-2 py-1.5 text-muted-foreground outline-none transition-colors data-highlighted:bg-accent data-highlighted:text-foreground"
                >
                  {item.icon}
                  {item.title}
                </a>
              </DropdownMenu.Item>
            ))}
          </DropdownMenu.Content>
        </DropdownMenu.Portal>
      </DropdownMenu.Root>
    </div>
  );
}

type Neighbour = { name: string; url: string } | undefined;

export function PageNavigation({
  previous,
  next,
}: {
  previous: Neighbour;
  next: Neighbour;
}) {
  const arrow = (
    target: Neighbour,
    label: string,
    icon: typeof Copy01Icon,
  ) =>
    target ? (
      <Link
        href={target.url}
        aria-label={`${label}: ${target.name}`}
        title={target.name}
        className={cn(button, 'w-8 rounded-md')}
      >
        <HugeiconsIcon icon={icon} strokeWidth={2} size={14} />
      </Link>
    ) : (
      <span className={cn(button, 'w-8 rounded-md opacity-40')} aria-hidden>
        <HugeiconsIcon icon={icon} strokeWidth={2} size={14} />
      </span>
    );

  return (
    <div className="flex items-center gap-2">
      {arrow(previous, 'Previous', ArrowLeft02Icon)}
      {arrow(next, 'Next', ArrowRight02Icon)}
    </div>
  );
}
