import type { ReactNode } from 'react';

/** The drawings used so far, from the old desk's set. */
const ICONS = {
  inbox:
    'M22 12h-6l-2 3h-4l-2-3H2M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z',
  user: 'M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
  activity: 'M22 12h-4l-3 9L9 3l-3 9H2',
  clock: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM12 6v6l4 2',
  spark: 'M12 3l1.9 5.8L20 10l-6.1 1.2L12 17l-1.9-5.8L4 10l6.1-1.2z',
};

interface CardProps {
  icon: keyof typeof ICONS;
  title: string;
  subtitle?: string;
  children: ReactNode;
}

export function Card({ icon, title, subtitle, children }: CardProps) {
  return (
    <section className="flex min-w-0 flex-none flex-col rounded-card border border-line bg-surface">
      <header className="flex items-center gap-2.5 pt-3 pr-3.5 pl-3">
        <span className="grid size-7.5 flex-none place-items-center rounded-full bg-ink text-surface">
          <svg
            width={15}
            height={15}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={1.75}
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden
          >
            <path d={ICONS[icon]} />
          </svg>
        </span>
        <div className="min-w-0 leading-tight">
          <h2 className="text-sm font-bold tracking-snug">{title}</h2>
          {subtitle && <p className="text-xs text-muted">{subtitle}</p>}
        </div>
      </header>
      <div className="flex flex-col gap-2.5 px-3.5 pt-3 pb-3.5">{children}</div>
    </section>
  );
}
