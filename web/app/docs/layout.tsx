import { DocsLayout } from 'fumadocs-ui/layouts/docs';
import {
  SidebarProvider,
  SidebarTrigger,
  useSidebar,
} from 'fumadocs-ui/layouts/docs/slots/sidebar';
import type { ReactNode } from 'react';

import { Header } from '@/components/layout/header';
import { Sidebar } from '@/components/layout/sidebar';
import { docsPageTree } from '@/lib/docs/source';

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <DocsLayout
      tree={docsPageTree}
      slots={{
        header: Header,
        sidebar: {
          provider: SidebarProvider,
          root: Sidebar,
          trigger: SidebarTrigger,
          useSidebar,
        },
      }}
      containerProps={{
        className:
          'mx-auto max-w-[1670px] pt-(--fd-banner-height) [--fd-banner-height:--spacing(14)] md:[--fd-banner-height:--spacing(17)]',
      }}
    >
      <div className="col-[main-start/toc-end] row-[1/-1] grid grid-cols-subgrid grid-rows-subgrid">
        {children}
      </div>
    </DocsLayout>
  );
}
