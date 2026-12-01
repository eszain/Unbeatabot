import type { TOCItemType } from 'fumadocs-core/toc';
import type { ReactNode } from 'react';

export interface DocPageMeta {
  slug: string[];
  url: string;
  title: string;
  description: string;
  section: string;
  toc: TOCItemType[];
  keywords: string[];
  markdown: string;
}

export interface DocPage extends DocPageMeta {
  render: () => ReactNode;
}
