import { cn } from 'cn';
import type { ReactNode } from 'react';

export function DocH2({ id, children }: { id: string; children: ReactNode }) {
  return (
    <h2 id={id} className="group scroll-mt-24">
      <a href={`#${id}`} className="no-underline hover:underline underline-offset-4">
        {children}
      </a>
    </h2>
  );
}

export function DocH3({ id, children }: { id: string; children: ReactNode }) {
  return (
    <h3 id={id} className="group scroll-mt-24">
      <a href={`#${id}`} className="no-underline hover:underline underline-offset-4">
        {children}
      </a>
    </h3>
  );
}

export function DocSteps({
  className,
  children,
}: {
  className?: string;
  children: ReactNode;
}) {
  return <div className={cn('fd-steps', className)}>{children}</div>;
}

export function DocStep({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="fd-step">
      <h3 className="mt-0 text-base font-medium">{title}</h3>
      {children}
    </div>
  );
}
