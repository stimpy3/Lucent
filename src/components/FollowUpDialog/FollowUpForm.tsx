'use client';

import { useState } from 'react';
import { Avatar } from '@/components/ui/Avatar/Avatar';
import { Button } from '@/components/ui/Button/Button';
import { Icon } from '@/components/ui/Icon/Icon';
import { Modal } from '@/components/ui/Modal/Modal';
import { CUSTOMERS } from '@/data/customers';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import type { CustomerId } from '@/types';

const DUE_OPTIONS = ['Fri 11 Dec', 'Mon 14 Dec', 'Wed 16 Dec'];

const DEFAULT_PROMISES: Partial<Record<CustomerId, string>> = {
  okafor: "I'll text you by Monday 14 Dec with the merchant's response on DSP-20931.",
};

export function FollowUpForm({ callId, customerId }: { callId: string; customerId: CustomerId }) {
  const [promise, setPromise] = useState(
    DEFAULT_PROMISES[customerId] ?? "I'll get back to you with an update.",
  );
  const [due, setDue] = useState(DUE_OPTIONS[1]);
  const createFollowUp = useCallCenter((s) => s.createFollowUp);
  const closeFollowUp = useCallCenter((s) => s.closeFollowUp);

  return (
    <Modal className="flex max-w-120 flex-col gap-3.5 p-5">
      <div className="flex items-center gap-2.5">
        <Avatar size="md" tone="accent">
          <Icon name="clock" />
        </Avatar>
        <h2 className="text-lg font-extrabold">Leave open and follow up</h2>
      </div>
      <p className="text-body text-muted">
        Creates an open ticket for {CUSTOMERS[customerId].name}. Write the promise as you said it to the
        customer.
      </p>

      <label className="flex flex-col gap-1.5 text-xs font-bold">
        Promise to customer
        <textarea
          value={promise}
          onChange={(event) => setPromise(event.target.value)}
          className="min-h-21 resize-y rounded-lg border border-line bg-surface-soft px-3 py-2.5 text-body leading-normal font-medium"
        />
      </label>

      <div className="flex flex-col gap-1.5 text-xs font-bold">
        Due
        <div className="flex gap-1.5">
          {DUE_OPTIONS.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setDue(option)}
              className={cn(
                'flex-1 rounded-control border py-2 text-xs font-bold',
                option === due ? 'border-ink bg-ink text-surface' : 'border-line',
              )}
            >
              {option}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-1 flex justify-end gap-2">
        <Button variant="outline" onClick={closeFollowUp}>
          Cancel
        </Button>
        <Button onClick={() => createFollowUp(callId, promise, due)}>Create ticket &amp; end call</Button>
      </div>
    </Modal>
  );
}
