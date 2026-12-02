'use client';

import {
  CommandIcon,
  GithubIcon,
  Menu01Icon,
  Search01Icon,
} from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { cn } from 'cn';
import { useSidebar } from 'fumadocs-ui/layouts/docs/slots/sidebar';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useMemo, useState, type ComponentProps } from 'react';

import { LogoMark } from '@/components/site/logo';
import { iconButton, ThemeToggle } from '@/components/site/theme-toggle';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/dialog';
import { DOCS_META } from '@/lib/docs/source';
import { gitConfig } from '@/lib/shared';

export const DOCS_NAV_ITEMS = [
  { title: 'Home', url: '/' },
  { title: 'Docs', url: '/docs' },
  { title: 'Play', url: '/play' },
  { title: 'Demonstration', url: '/demonstration' },
  { title: 'Calibration', url: '/docs/calibration' },
  { title: 'Hardware', url: '/docs/hardware' },
];

function isActive(pathname: string, url: string) {
  if (url === '/' || url === '/docs') return pathname === url;
  return pathname === url || pathname.startsWith(`${url}/`);
}

function DocsSearchDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const router = useRouter();
  const [query, setQuery] = useState('');

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return DOCS_META;
    return DOCS_META.filter((page) => {
      const haystack = [
        page.title,
        page.description,
        page.section,
        ...page.keywords,
        ...page.toc.map((item) => String(item.title)),
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [query]);

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        onOpenChange(next);
        if (!next) setQuery('');
      }}
    >
      <DialogContent className="p-4 sm:p-5">
        <DialogTitle className="text-base font-medium">Search docs</DialogTitle>
        <DialogDescription className="sr-only">
          Filter Unbeatabot documentation pages and sections.
        </DialogDescription>
        <div className="mt-3 flex items-center gap-2 rounded-lg border bg-accent/40 px-3 py-2">
          <HugeiconsIcon
            icon={Search01Icon}
            strokeWidth={2}
            size={16}
            className="shrink-0 text-muted-foreground"
          />
          <input
            type="search"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search calibration, markers, Kinova, web bridge..."
            className="w-full bg-transparent text-sm outline-none placeholder:text-muted-foreground"
          />
        </div>
        <div className="mt-3 max-h-80 overflow-y-auto pr-1">
          {results.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">
              No matching documentation pages.
            </p>
          ) : (
            <ul className="flex flex-col gap-1">
              {results.map((page) => (
                <li key={page.url}>
                  <button
                    type="button"
                    onClick={() => {
                      onOpenChange(false);
                      setQuery('');
                      router.push(page.url);
                    }}
                    className="flex w-full flex-col items-start rounded-lg px-3 py-2 text-left transition-colors hover:bg-accent"
                  >
                    <span className="text-[11px] font-medium text-muted-foreground">
                      {page.section}
                    </span>
                    <span className="text-sm font-medium text-foreground">
                      {page.title}
                    </span>
                    <span className="line-clamp-1 text-xs text-muted-foreground">
                      {page.description}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

function SearchButton() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex h-8 w-40 max-w-full min-w-0 items-center justify-between gap-2 rounded-md bg-accent pr-1.5 pl-3 text-sm text-muted-foreground transition-colors hover:bg-accent/70 sm:w-48 lg:w-56 xl:w-64"
      >
        <span className="truncate">Search...</span>
        <span className="flex shrink-0 items-center gap-1">
          <kbd className="flex size-5 items-center justify-center rounded-[4px] border bg-background">
            <HugeiconsIcon icon={CommandIcon} strokeWidth={2} size={10} />
          </kbd>
          <kbd className="flex size-5 items-center justify-center rounded-[4px] border bg-background text-[0.625rem] leading-none">
            K
          </kbd>
        </span>
      </button>
      <DocsSearchDialog open={open} onOpenChange={setOpen} />
    </>
  );
}

export function GitHubLink({ className }: { className?: string }) {
  return (
    <a
      href={`https://github.com/${gitConfig.user}/${gitConfig.repo}`}
      rel="noreferrer noopener"
      target="_blank"
      aria-label="GitHub"
      className={cn(iconButton, className)}
    >
      <HugeiconsIcon icon={GithubIcon} strokeWidth={2} size={18} />
    </a>
  );
}

export function DocsSiteHeader({
  menu,
  ...props
}: ComponentProps<'header'> & { menu?: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <header
      {...props}
      className="fixed inset-x-0 top-0 z-40 h-14 bg-background [view-transition-name:header] md:h-17"
    >
      <div className="mx-auto flex h-full max-w-[1670px] items-center gap-3 px-3 md:px-5">
        <Link
          href="/"
          aria-label="Unbeatabot"
          className="flex h-8 items-center gap-2 rounded-md px-1.5 transition-colors hover:bg-accent"
        >
          <LogoMark className="size-5 md:size-4.5" />
          <span className="hidden text-sm font-semibold tracking-tight sm:inline">
            Unbeatabot
          </span>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {DOCS_NAV_ITEMS.map((item) => (
            <Link
              key={item.url}
              href={item.url}
              className={cn(
                'inline-flex h-8 items-center rounded-md px-3 text-sm text-neutral-700 transition-colors hover:text-black dark:text-neutral-200 dark:hover:text-white',
                isActive(pathname, item.url) && 'text-black dark:text-white',
              )}
            >
              {item.title}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex min-w-0 items-center gap-2 md:gap-3">
          <div className="min-w-0 shrink">
            <SearchButton />
          </div>
          <div className="flex items-center gap-1.5">
            <GitHubLink className="max-md:hidden" />
            <ThemeToggle className={menu ? 'max-md:hidden' : undefined} />
          </div>
          {menu ?? (
            <Link
              href="/docs"
              className="inline-flex h-8 items-center rounded-md px-3 text-sm md:hidden"
            >
              Docs
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

export function Header(props: ComponentProps<'header'>) {
  const { setOpen } = useSidebar();

  return (
    <DocsSiteHeader
      {...props}
      menu={
        <button
          type="button"
          aria-label="Open menu"
          onClick={() => setOpen(true)}
          className={cn(iconButton, 'md:hidden')}
        >
          <HugeiconsIcon icon={Menu01Icon} strokeWidth={2} size={20} />
        </button>
      }
    />
  );
}
