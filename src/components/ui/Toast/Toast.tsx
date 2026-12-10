'use client';

import { useEffect } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import { useCallCenter } from '@/store/call-center-store';

const VISIBLE_MS = 2800;

export function Toast() {
  const message = useCallCenter((s) => s.toast);
  const clearToast = useCallCenter((s) => s.clearToast);

  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(clearToast, VISIBLE_MS);
    return () => clearTimeout(timer);
  }, [message, clearToast]);

  if (!message) return null;

  return (
    <div className="fixed bottom-6 left-1/2 z-70 flex -translate-x-1/2 items-center gap-2.5 rounded-full bg-ink py-2.5 pr-4 pl-2.5 text-body font-semibold text-surface shadow-toast">
      <span className="grid size-6 place-items-center rounded-full bg-accent text-ink">
        <Icon name="check" size={13} />
      </span>
      {message}
    </div>
  );
}
