import { cn } from 'cn';

/** The mark: a tic-tac-toe grid with an O in the middle square. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth={2.4}
      strokeLinecap="round"
      aria-hidden="true"
      className={cn('block size-7', className)}
    >
      <path d="M12 4v24M20 4v24M4 12h24M4 20h24" />
      <circle cx="16" cy="16" r="2.6" fill="currentColor" stroke="none" />
    </svg>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('flex items-center gap-2.5 text-foreground', className)}>
      <LogoMark />
      <span className="text-xl font-semibold tracking-tight">Unbeatabot</span>
    </span>
  );
}
