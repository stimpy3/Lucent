// Fills in history for demo customers that don't have any recorded.
import { dominantEmotionLabel } from '@/lib/emotions';
import type { Call, ContactEntry, Customer, Transaction } from '@/types';

export function transactionsFor(customer: Customer): Transaction[] {
  if (customer.transactions) return customer.transactions;
  const account = customer.accounts[0].number;

  return [
    { date: '9 Dec', description: 'Card purchase · Whole Foods', account, amount: '−$86.40' },
    { date: '8 Dec', description: 'ACH · Utility payment', account, amount: '−$142.10' },
    { date: '5 Dec', description: 'Payroll deposit', account, amount: '+$2,880.00' },
    { date: '2 Dec', description: 'Card purchase · Shell', account, amount: '−$51.77' },
  ];
}

export function historyFor(customer: Customer, liveCall?: Call): ContactEntry[] {
  if (customer.history) return customer.history;

  return [
    {
      date: '10 Dec · today',
      channel: 'Phone · Ava',
      summary: `Current call: ${liveCall?.topic ?? 'general enquiry'}.`,
      peak: liveCall ? dominantEmotionLabel(liveCall.readings) : 'Calm 0.60',
      peakLevel: liveCall?.escalation ?? 0.3,
    },
    {
      date: '14 Sep · 10:20',
      channel: 'Chat · Ava',
      summary: 'Updated contact details.',
      peak: 'Calm 0.82',
      peakLevel: 0.15,
    },
  ];
}
