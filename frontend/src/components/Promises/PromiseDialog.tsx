'use client';

import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';
import { PromiseForm } from './PromiseForm';

export function PromiseDialog() {
  const callId = useApp((s) => s.promiseCallId);
  const call = useDesk((s) => s.calls.find((c) => c.id === callId));

  // Keyed so the form starts fresh for each call.
  return call?.borrowerId ? <PromiseForm key={call.id} call={call} borrowerId={call.borrowerId} /> : null;
}
