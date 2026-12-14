'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import type { IconName } from '@/components/ui/Icon/paths';
import { BRAND } from '@/config';
import { get } from '@/lib/api';
import { cn } from '@/lib/cn';
import { EthicsNote } from './EthicsNote';

interface Page {
  href: string;
  label: string;
  icon: IconName;
}

const PAGES: Page[] = [
  { href: '/chats', label: 'Chats', icon: 'message' },
  { href: '/tickets', label: 'Tickets', icon: 'inbox' },
];
/** For checking how it works, kept apart on the right. */
const TOOLS: Page[] = [
  { href: '/talk', label: 'Talk', icon: 'phone' },
  { href: '/matrix', label: 'Matrix', icon: 'grid' },
  { href: '/dev', label: 'Dev', icon: 'cpu' },
];

function Links({ label, pages }: { label: string; pages: Page[] }) {
  const pathname = usePathname();

  return (
    <nav aria-label={label} className="flex gap-1 rounded-full bg-surface p-1">
      {pages.map(({ href, label, icon }) => (
        <Link
          key={href}
          href={href}
          aria-current={pathname === href ? 'page' : undefined}
          className={cn(
            'flex items-center gap-1.5 rounded-full px-3.5 py-1.75 text-body font-bold',
            pathname === href ? 'bg-ink text-surface' : 'hover:bg-accent-soft hover:text-accent-ink',
          )}
        >
          <Icon name={icon} size={14} />
          {label}
        </Link>
      ))}
    </nav>
  );
}

/** Whether the backend answers, asked every few seconds, so a stopped one is seen before a call. */
function Backend() {
  const [up, setUp] = useState<boolean | null>(null);
  useEffect(() => {
    const look = () =>
      get('health').then(
        () => setUp(true),
        () => setUp(false),
      );
    void look();
    const timer = setInterval(look, 5000);
    return () => clearInterval(timer);
  }, []);

  return (
    <span
      role="status"
      className={cn(
        'flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-bold',
        up === false ? 'bg-distressed-soft text-distressed-ink' : 'text-muted',
      )}
    >
      <span
        aria-hidden
        className={cn('size-2 rounded-full', up === null ? 'bg-line' : up ? 'bg-calm' : 'bg-distressed')}
      />
      {up === null ? 'Checking' : up ? 'Backend on' : 'Backend off'}
    </span>
  );
}

export function TopBar() {
  return (
    <header className="flex flex-none items-center gap-6 px-4 py-3">
      <span className="flex items-center gap-2 text-base font-extrabold tracking-tight">
        <span className="grid size-7 place-items-center rounded-full bg-ink text-accent">
          <Icon name="voice" size={15} strokeWidth={2.25} />
        </span>
        {BRAND}
      </span>
      <Links label="Pages" pages={PAGES} />
      <div className="ml-auto flex items-center gap-3">
        <Backend />
        <EthicsNote />
        <Links label="Monitoring tools" pages={TOOLS} />
      </div>
    </header>
  );
}
