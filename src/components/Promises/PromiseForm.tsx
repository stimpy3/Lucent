'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Modal } from '@/components/ui/Modal/Modal';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { CURRENT_AGENT } from '@/config';
import { BORROWERS } from '@/data/borrowers';
import { cn } from '@/lib/cn';
import { elapsed, transcriptFor } from '@/lib/desk';
import { firstName } from '@/lib/format';
import { CREDIBILITY, shortDate, statusAtCapture, TODAY } from '@/lib/promises';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

const DUE_OPTIONS = [TODAY, '2026-12-11', '2026-12-14', '2026-12-16'];
const INPUT = 'rounded-lg border border-line bg-surface-soft px-3 py-2.5 text-body font-medium';

/** Records what the borrower said they will pay, then ends the call. */
export function PromiseForm({ call, borrowerId }: { call: DeskCall; borrowerId: string }) {
  const borrower = BORROWERS[borrowerId];
  const [amount, setAmount] = useState(String(borrower.loan.emi));
  const [due, setDue] = useState(DUE_OPTIONS[2]);
  const [words, setWords] = useState('');
  const addPromise = useApp((s) => s.addPromise);
  const close = useApp((s) => s.closePromiseForm);
  const showToast = useApp((s) => s.showToast);
  const resolve = useDesk((s) => s.resolve);

  const rupeeAmount = Number(amount);
  const valid = Number.isInteger(rupeeAmount) && rupeeAmount > 0 && words.trim() !== '';
  const status = statusAtCapture(call);

  const save = () => {
    const said = transcriptFor(call)
      .filter((item) => item.speaker === 'cust')
      .slice(-2)
      .map((item): [string, string] => [firstName(borrower.name), item.text]);
    const id = addPromise({
      borrowerId,
      amount: rupeeAmount,
      due,
      status,
      words: words.trim(),
      recordedBy: CURRENT_AGENT.name,
      callId: call.id,
      second: elapsed(call),
      state: call.state,
      excerpt: said,
    });
    resolve(call.id);
    showToast(`${id} saved${status === 'needs human' ? ' · needs human' : ''}`);
  };

  return (
    <Modal className="flex max-w-120 flex-col gap-3.5 p-5">
      <h2 className="text-lg font-extrabold">Record a promise to pay</h2>
      <div className="flex items-center gap-2 text-body text-muted">
        {borrower.name}
        {call.state && <StateTag state={call.state} />}
      </div>

      <label className="flex flex-col gap-1.5 text-xs font-bold">
        Amount (₹)
        <input
          inputMode="numeric"
          value={amount}
          onChange={(event) => setAmount(event.target.value)}
          className={INPUT}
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
              {option === TODAY ? 'Today' : shortDate(option)}
            </button>
          ))}
        </div>
      </div>

      <label className="flex flex-col gap-1.5 text-xs font-bold">
        What the borrower said
        <textarea value={words} onChange={(event) => setWords(event.target.value)} className={INPUT} />
      </label>

      <p className={cn('text-xs font-semibold', status === 'needs human' ? 'text-warn' : 'text-muted')}>
        {status === 'needs human' && 'Saved as “needs human”, not a firm promise. '}
        {CREDIBILITY}.
      </p>

      <div className="flex justify-end gap-2">
        <Button variant="outline" onClick={close}>
          Cancel
        </Button>
        <Button disabled={!valid} onClick={save} className="disabled:opacity-50">
          Save &amp; end call
        </Button>
      </div>
    </Modal>
  );
}
