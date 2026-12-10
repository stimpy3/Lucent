'use client';

import { useCallCenter } from '@/store/call-center-store';
import { FollowUpForm } from './FollowUpForm';

export function FollowUpDialog() {
  const call = useCallCenter((s) => s.calls.find((c) => c.id === s.followUpCallId));

  // Keyed so the form starts fresh for each call.
  return call ? <FollowUpForm key={call.id} callId={call.id} customerId={call.customerId} /> : null;
}
