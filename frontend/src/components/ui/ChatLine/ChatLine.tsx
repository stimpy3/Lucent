import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

interface ChatLineProps {
  from: 'agent' | 'borrower' | 'system';
  label?: string;
  /** A system line that matters, such as a handoff. */
  alert?: boolean;
  children: ReactNode;
}

const SIDES = {
  agent: 'max-w-[85%] self-start bg-surface-sunken p-2.5 text-sm',
  borrower: 'max-w-[85%] self-end bg-accent-soft p-2.5 text-sm',
  system: 'self-center border border-line px-2.5 py-1 text-2xs font-semibold text-muted',
};

/** One line of a conversation. Goes inside a list laid out as a column. */
export function ChatLine({ from, label, alert, children }: ChatLineProps) {
  return (
    <li
      className={cn('enter rounded-card', SIDES[from], alert && 'border-alert bg-alert-soft text-alert-ink')}
    >
      {label && <span className="block text-2xs font-bold text-muted">{label}</span>}
      {children}
    </li>
  );
}
