'use client';

import { useRouter } from 'next/navigation';
import { byUrgency, needsPerson } from '@/lib/desk';
import { useDesk } from '@/store/desk-store';

const BACKUP_SPECIALIST = 'Rosa Lindqvist';

/**
 * The call waiting longest for a person, or null. There is no way to dismiss it: someone takes it
 * here or it goes to a colleague, and the next one in line follows.
 */
export function useHandoff() {
  const router = useRouter();
  const calls = useDesk((s) => s.calls);
  const take = useDesk((s) => s.take);

  const [call, ...rest] = calls.filter(needsPerson).sort(byUrgency);
  if (!call) return null;

  return {
    call,
    alsoWaiting: rest.length,
    backupName: BACKUP_SPECIALIST,
    sendToBackup: () => take(call.id, BACKUP_SPECIALIST),
    take: () => {
      take(call.id);
      router.push('/console');
    },
  };
}

export type Handoff = NonNullable<ReturnType<typeof useHandoff>>;
