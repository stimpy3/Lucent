import Link from 'next/link';
import type { CSSProperties, ReactNode } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import type { IconName } from '@/components/ui/Icon/paths';
import { cn } from '@/lib/cn';

const TONES = {
  paper: 'border-line bg-surface',
  accent: 'border-accent bg-accent',
  soft: 'border-line-soft bg-surface-soft',
};

interface CardProps {
  tone?: keyof typeof TONES;
  className?: string;
  children: ReactNode;
}

export function Card({ tone = 'paper', className, children }: CardProps) {
  return (
    <section
      data-tone={tone}
      className={cn('group/card flex min-w-0 flex-none flex-col rounded-card border', TONES[tone], className)}
    >
      {children}
    </section>
  );
}

interface CardHeaderProps {
  icon: IconName;
  title: string;
  subtitle?: string;
  /** Colours for the icon's circle, when it shows a state. */
  iconClass?: string;
  iconStyle?: CSSProperties;
  /** The circle pops each time this changes, to show there is something new. */
  pulse?: string;
  /** Right-hand slot: a count or a CardAction. */
  children?: ReactNode;
}

export function CardHeader({
  icon,
  title,
  subtitle,
  iconClass,
  iconStyle,
  pulse,
  children,
}: CardHeaderProps) {
  return (
    <header className="flex items-center gap-2.5 pt-3 pr-3.5 pl-3">
      <div
        key={pulse} // a new key restarts the animation
        style={iconStyle}
        className={cn(
          'grid size-7.5 flex-none place-items-center rounded-full bg-line-soft transition-colors group-data-[tone=accent]/card:bg-surface group-data-[tone=accent]/card:text-ink group-data-[tone=soft]/card:bg-surface group-data-[tone=soft]/card:text-ink',
          pulse && 'animate-[icon-pop_0.6s_ease-out] motion-reduce:animate-none',
          iconClass ?? 'text-ink-subtle', // one text colour only, or the stylesheet's order decides
        )}
      >
        <Icon name={icon} size={15} />
      </div>
      <div className="min-w-0 flex-1 leading-tight">
        <h2 className="text-sm font-bold tracking-snug">{title}</h2>
        {subtitle && (
          <p className="text-xs text-muted group-data-[tone=accent]/card:text-accent-ink">{subtitle}</p>
        )}
      </div>
      {children}
    </header>
  );
}

export function CardBody({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn('flex min-h-0 flex-1 flex-col px-3.5 pt-3 pb-3.5', className ?? 'gap-2.5')}>
      {children}
    </div>
  );
}

interface CardActionProps {
  href: string;
  children: ReactNode;
}

export function CardAction({ href, children }: CardActionProps) {
  return (
    <Link
      href={href}
      className="flex items-center gap-1.5 rounded-md border border-line px-2.5 py-1.25 text-xs font-semibold whitespace-nowrap group-data-[tone=accent]/card:border-ink hover:bg-surface-sunken group-data-[tone=accent]/card:hover:bg-accent-hover"
    >
      {children}
      <Icon name="arrow" size={13} />
    </Link>
  );
}
