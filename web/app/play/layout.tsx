import { SiteFooter } from '@/components/site/site-footer';
import { SiteHeader } from '@/components/site/site-header';
import { getGitHubStars } from '@/lib/github-stars';

export default async function Layout({ children }: { children: React.ReactNode }) {
  const stars = await getGitHubStars();
  return (
    <>
      <SiteHeader stars={stars} />
      <main className="flex flex-1 flex-col">{children}</main>
      <SiteFooter />
    </>
  );
}
