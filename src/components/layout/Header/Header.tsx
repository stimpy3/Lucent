import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Icon } from '@/components/ui/Icon/Icon';
import { BRAND } from '@/config';
import { NavTabs } from './NavTabs';
import { ShiftStatus } from './ShiftStatus';

export function Header() {
  return (
    <header className="flex flex-none items-center gap-5 px-4 py-3">
      <div className="flex items-center gap-2.5 pr-2">
        <Avatar tone="brand" size="md">
          <Icon name="activity" size={17} strokeWidth={2} />
        </Avatar>
        <div className="flex flex-col leading-none">
          <span className="text-base font-extrabold tracking-tight whitespace-nowrap">{BRAND.name}</span>
          <span className="mt-0.5 text-2xs font-medium text-muted">{BRAND.product}</span>
        </div>
      </div>

      <NavTabs />

      <div className="ml-auto flex items-center gap-2.5">
        <div className="flex h-9.5 w-65 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-body text-muted">
          <Icon name="search" size={15} />
          Search customers, calls, tickets
        </div>
        <ShiftStatus />
      </div>
    </header>
  );
}
