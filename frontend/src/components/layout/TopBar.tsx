'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { BRAND } from '@/config';
import { cn } from '@/lib/cn';

const PAGES = [
  { href: '/', label: 'Chats' },
  { href: '/tickets', label: 'Tickets' },
  { href: '/talk', label: 'Talk' },
  { href: '/matrix', label: 'Matrix' },
  { href: '/dev', label: 'Dev' },
];

export function TopBar() {
  const pathname = usePathname();

  return (
    <header className="flex flex-none items-center gap-6 px-4 py-3">
      <span className="text-base font-extrabold tracking-tight">{BRAND}</span>
      <nav className="flex gap-1.5 rounded-card border border-line bg-surface p-1">
        {PAGES.map(({ href, label }) => (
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
    </header>
  );
}
