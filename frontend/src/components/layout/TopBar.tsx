'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { BRAND } from '@/config';
import { cn } from '@/lib/cn';
import { EthicsNote } from './EthicsNote';

const PAGES = [
  { href: '/', label: 'Talk' },
  { href: '/tickets', label: 'Tickets' },
];
/** For checking how it works, kept apart on the right. */
const TOOLS = [
  { href: '/chats', label: 'Chats' },
  { href: '/matrix', label: 'Matrix' },
  { href: '/dev', label: 'Dev' },
];

function Links({ label, pages }: { label: string; pages: typeof PAGES }) {
  const pathname = usePathname();

  return (
    <nav aria-label={label} className="flex gap-1.5 rounded-card border border-line bg-surface p-1">
      {pages.map(({ href, label }) => (
        <Link
          key={href}
          href={href}
          aria-current={pathname === href ? 'page' : undefined}
          className={cn(
            'rounded-control px-3 py-1.75 text-body font-bold',
            pathname === href && 'bg-ink text-surface',
          )}
        >
          {label}
        </Link>
      ))}
    </nav>
  );
}

export function TopBar() {
  return (
    <header className="flex flex-none items-center gap-6 px-4 py-3">
      <span className="text-base font-extrabold tracking-tight">{BRAND}</span>
      <Links label="Pages" pages={PAGES} />
      <div className="ml-auto flex items-center gap-3">
        <EthicsNote />
        <Links label="Monitoring tools" pages={TOOLS} />
      </div>
    </header>
  );
}
