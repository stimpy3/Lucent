'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icon } from '@/components/ui/Icon/Icon';
import type { IconName } from '@/components/ui/Icon/paths';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import { isOnTheLine } from '@/lib/desk';
import { useDesk } from '@/store/desk-store';

interface Tab {
  label: string;
  icon: IconName;
  href: string;
  /** Path prefix that marks the tab active. */
  match: string;
  count?: number;
}

export function NavTabs() {
  const pathname = usePathname();
  const liveCount = useDesk((s) => s.calls.filter(isOnTheLine).length);
  const ticketCount = useCallCenter((s) => s.tickets.length);
  const customerId = useCallCenter((s) => s.lastViewedCustomerId);

  const tabs: Tab[] = [
    { label: 'Home', icon: 'home', href: '/home', match: '/home' },
    { label: 'Live console', icon: 'phone', href: '/console', match: '/console', count: liveCount },
    { label: 'Open tickets', icon: 'inbox', href: '/tickets', match: '/tickets', count: ticketCount },
    { label: 'Customer account', icon: 'user', href: `/account/${customerId}`, match: '/account' },
  ];

  return (
    <nav className="flex gap-1.5 rounded-card border border-line bg-surface p-1">
      {tabs.map((tab) => {
        const active = pathname.startsWith(tab.match);
        return (
          <Link
            key={tab.match}
            href={tab.href}
            className={cn(
              'flex items-center gap-2 rounded-control px-3 py-1.75 text-body font-bold whitespace-nowrap',
              active && 'bg-ink text-surface',
            )}
          >
            <Icon name={tab.icon} size={15} />
            {tab.label}
            {tab.count !== undefined && (
              <span
                className={cn(
                  'rounded-sm px-1.5 py-px font-mono text-2xs font-medium text-ink',
                  active ? 'bg-accent' : 'bg-surface-sunken',
                )}
              >
                {tab.count}
              </span>
            )}
          </Link>
        );
      })}
    </nav>
  );
}
