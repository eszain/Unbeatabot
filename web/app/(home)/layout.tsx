import { IntroProvider } from '@/components/home/intro';
import { SiteFooter } from '@/components/site/site-footer';
import { SiteHeader } from '@/components/site/site-header';

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <IntroProvider>
      <SiteHeader />
      <main className="flex flex-1 flex-col">{children}</main>
      <SiteFooter />
    </IntroProvider>
  );
}
