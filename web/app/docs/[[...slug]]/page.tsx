import {
  DocsBody,
  DocsDescription,
  DocsPage,
  DocsTitle,
} from 'fumadocs-ui/layouts/docs/page';
import {
  TOCPopover,
  TOCProvider,
} from 'fumadocs-ui/layouts/docs/page/slots/toc';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';

import { CopyPage, PageNavigation } from '@/components/docs/page-actions';
import { Footer } from '@/components/layout/footer';
import { TOC } from '@/components/layout/toc';
import { renderDocPage } from '@/lib/docs/pages';
import {
  DOCS_META,
  getDocMeta,
  getDocNeighbours,
} from '@/lib/docs/source';
import { appName, gitConfig } from '@/lib/shared';

type DocsPageRouteProps = {
  params: Promise<{ slug?: string[] }>;
};

export default async function Page({ params }: DocsPageRouteProps) {
  const { slug } = await params;
  const page = getDocMeta(slug);
  if (!page) notFound();

  const body = renderDocPage(page.url);
  if (!body) notFound();

  const { previous, next } = getDocNeighbours(page.url);
  const slugPath = slug?.length ? slug.join('/') : 'introduction';
  const githubUrl = `https://github.com/${gitConfig.user}/${gitConfig.repo}/blob/${gitConfig.branch}/web/lib/docs/content/${slugPath}.tsx`;

  return (
    <DocsPage
      toc={page.toc}
      breadcrumb={{ enabled: false }}
      footer={{ enabled: false }}
      tableOfContentPopover={{ enabled: false }}
      slots={{
        toc: { provider: TOCProvider, main: TOC, popover: TOCPopover },
      }}
      className="md:pt-6 xl:pt-6"
    >
      <div className="flex items-start justify-between gap-4">
        <DocsTitle className="font-medium">{page.title}</DocsTitle>
        <div className="flex shrink-0 items-center gap-2">
          <CopyPage markdown={page.markdown} githubUrl={githubUrl} />
          <PageNavigation previous={previous} next={next} />
        </div>
      </div>
      <DocsDescription className="-mt-2 mb-2">
        {page.description}
      </DocsDescription>
      <DocsBody>{body}</DocsBody>
      <Footer />
    </DocsPage>
  );
}

export function generateStaticParams() {
  return DOCS_META.map((page) => ({ slug: page.slug }));
}

export async function generateMetadata({
  params,
}: DocsPageRouteProps): Promise<Metadata> {
  const { slug } = await params;
  const page = getDocMeta(slug);
  if (!page) notFound();

  return {
    title: page.title,
    description: page.description,
    alternates: { canonical: page.url },
    openGraph: {
      type: 'article',
      url: page.url,
      siteName: appName,
      title: page.title,
      description: page.description,
    },
  };
}
