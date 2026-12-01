'use client';

import {
  BookOpen02Icon,
  CpuIcon,
  Globe02Icon,
  Menu01Icon,
} from '@hugeicons/core-free-icons';
import { HugeiconsIcon, type IconSvgElement } from '@hugeicons/react';
import { cn } from 'cn';
import type * as PageTree from 'fumadocs-core/page-tree';
import {
  SidebarContent,
  SidebarDrawerContent,
  SidebarDrawerOverlay,
  SidebarItem,
} from 'fumadocs-ui/components/sidebar/base';
import { useTreeContext } from 'fumadocs-ui/contexts/tree';
import type { SidebarProps } from 'fumadocs-ui/layouts/docs/slots/sidebar';
import { usePathname } from 'next/navigation';
import type { ReactNode } from 'react';

import { ThemeToggle } from '@/components/site/theme-toggle';

import { AnimatedNav, NavItemContent, useNavHover } from './animated-nav';
import { DOCS_NAV_ITEMS, GitHubLink } from './header';

type NavLink = { name: ReactNode; url: string; active: boolean };

const SECTION_ICONS: Record<string, IconSvgElement> = {
  'Getting Started': BookOpen02Icon,
  'Robot & Vision': CpuIcon,
  'Web App & Support': Globe02Icon,
};

function SectionTitle({
  icon,
  children,
}: {
  icon: IconSvgElement;
  children: ReactNode;
}) {
  return (
    <p className="mb-2 flex items-center gap-2 px-2">
      <span className="relative flex size-5 items-center justify-center rounded-[5px] bg-border text-muted-foreground">
        <HugeiconsIcon icon={icon} strokeWidth={2} size={12} />
        <span className="absolute top-full left-1/2 h-2 w-px translate-x-[calc(-50%-0.5px)] bg-border" />
      </span>
      <span className="text-[13px] text-neutral-500">{children}</span>
    </p>
  );
}

function Item({ id, name, url, active }: NavLink & { id: string }) {
  const { hovered, hoverProps } = useNavHover(id);
  return (
    <SidebarItem
      href={url}
      active={active}
      className="relative ml-2 flex items-center py-1.5 pr-1 pl-4 text-start"
      {...hoverProps}
    >
      <NavItemContent active={active} hovered={hovered}>
        {name}
      </NavItemContent>
    </SidebarItem>
  );
}

function Section({
  title,
  icon,
  links,
}: {
  title: string;
  icon: IconSvgElement;
  links: NavLink[];
}) {
  if (links.length === 0) return null;
  return (
    <div className="mb-6 flex flex-col">
      <SectionTitle icon={icon}>{title}</SectionTitle>
      {links.map((link) => (
        <Item key={link.url} id={`${title}:${link.url}`} {...link} />
      ))}
    </div>
  );
}

function SidebarScroll({ children }: { children: ReactNode }) {
  return (
    <div
      data-slot="sidebar-scroll"
      className="min-h-0 flex-1 scroll-fade-y overflow-y-auto overscroll-none px-6 pt-6 pb-8 [scrollbar-width:none] md:pb-18"
    >
      {children}
    </div>
  );
}

function MenuSection() {
  return (
    <Section
      title="Menu"
      icon={Menu01Icon}
      links={DOCS_NAV_ITEMS.map((item) => ({
        name: item.title,
        url: item.url,
        active: false,
      }))}
    />
  );
}

function SidebarBody({ mobile }: { mobile: boolean }) {
  const { root } = useTreeContext();
  const pathname = usePathname();

  const folders = root.children.filter(
    (node): node is PageTree.Folder => node.type === 'folder',
  );
  const topPages = root.children.filter(
    (node): node is PageTree.Item => node.type === 'page',
  );

  return (
    <SidebarScroll>
      <AnimatedNav>
        {mobile && <MenuSection />}
        {topPages.length > 0 && (
          <Section
            title="Docs"
            icon={BookOpen02Icon}
            links={topPages.map((page) => ({
              name: page.name,
              url: page.url,
              active: pathname === page.url,
            }))}
          />
        )}
        {folders.map((folder) => {
          const title = String(folder.name);
          const links = folder.children.flatMap((child) =>
            child.type === 'page'
              ? [
                  {
                    name: child.name,
                    url: child.url,
                    active: pathname === child.url,
                  },
                ]
              : [],
          );
          return (
            <Section
              key={title}
              title={title}
              icon={SECTION_ICONS[title] ?? BookOpen02Icon}
              links={links}
            />
          );
        })}
      </AnimatedNav>
    </SidebarScroll>
  );
}

export function Sidebar({ className }: SidebarProps) {
  return (
    <>
      <SidebarContent>
        {({ ref }) => (
          <div className="sticky top-(--fd-docs-row-1) z-20 h-[calc(var(--fd-docs-height)-var(--fd-docs-row-1))] [grid-area:sidebar] max-md:hidden md:layout:[--fd-sidebar-width:268px]">
            <aside
              id="nd-sidebar"
              ref={ref as React.Ref<HTMLElement>}
              className={cn(
                'absolute inset-y-0 inset-s-0 flex w-full flex-col items-end pt-3 text-sm *:w-(--fd-sidebar-width)',
                className,
              )}
            >
              <SidebarBody mobile={false} />
            </aside>
          </div>
        )}
      </SidebarContent>

      <SidebarDrawerOverlay className="fixed inset-0 z-40 backdrop-blur-xs data-[state=closed]:animate-fd-fade-out data-[state=open]:animate-fd-fade-in" />
      <SidebarDrawerContent className="fixed inset-y-0 inset-e-0 z-40 flex w-[85%] max-w-[380px] flex-col border-s bg-background text-[0.9375rem] shadow-lg data-[state=closed]:animate-fd-sidebar-out data-[state=open]:animate-fd-sidebar-in">
        <SidebarBody mobile />
        <div className="flex items-center justify-between border-t p-3">
          <GitHubLink />
          <ThemeToggle />
        </div>
      </SidebarDrawerContent>
    </>
  );
}
