import { line, readings } from '@/lib/script';
import type { CustomerId, Suggestion } from '@/types';

/** Suggested lines per customer; "fallback" covers everyone else. */
export const SUGGESTIONS: Partial<Record<CustomerId, Suggestion[]>> & { fallback: Suggestion[] } = {
  okafor: [
    {
      text: "Margaret, this is Jordan from card disputes. I've read everything you told Ava, so you won't need to explain it again.",
      reason: "She said “third time I'm explaining this”. Frustration is driven by repetition.",
      sources: ['Transcript', 'Readings'],
      reply: line(
        'cust',
        "Okay. Thank you. That's honestly all I wanted.",
        readings(0.55, 0.6, 0.45, 0.1, 0.3),
      ),
    },
    {
      text: "I'm approving a provisional credit of $1,284.60 now. It'll be in your checking within the hour, before your rent goes out tomorrow.",
      reason:
        'Checking ••4410 holds $812.40; rent ACH of $1,950.00 posts Fri 11 Dec. Credits over $1,000 need your approval.',
      sources: ['Account'],
      action: 'Approve credit',
      actionNote: 'Provisional credit $1,284.60 to ••4410 approved by Jordan Pike',
      reply: line('cust', 'Within the hour? Alright. That helps a lot.', readings(0.25, 0.3, 0.3, 0.1, 0.6)),
    },
    {
      text: "On Monday you were told 48 hours. That shouldn't have happened, and I've flagged it so it gets corrected.",
      reason: 'The 7 Dec call promised a reversal in 48h. Follow-up OT-3310 is overdue.',
      sources: ['History', 'Open ticket'],
      reply: line(
        'cust',
        'I appreciate that. The person on Monday sounded very sure.',
        readings(0.35, 0.4, 0.3, 0.1, 0.45),
      ),
    },
    {
      text: "The merchant has 10 business days to respond. I'll text you by Monday the 14th with an update either way.",
      reason: 'Contact preference is SMS. Merchant response window closes 18 Dec.',
      sources: ['Account', 'Policy'],
      reply: line('cust', 'Text is fine. Monday works.', readings(0.15, 0.2, 0.2, 0.05, 0.75)),
    },
  ],
  brennan: [
    {
      text: "Tom, I'm Jordan. I'm sorry nobody called you back on Wednesday. That's on us.",
      reason: 'Missed callback (OT-3302, overdue). Frustration 0.72.',
      sources: ['Transcript', 'Open ticket'],
      reply: line('cust', 'Okay. Thanks for saying that.', readings(0.35, 0.5, 0.35, 0.1, 0.3)),
    },
    {
      text: 'Both pay stub uploads came through, on the 3rd and the 8th. Underwriting has what it needs.',
      reason: 'Documents on file: 2 uploads. Ava only saw the first.',
      sources: ['Account'],
      reply: line('cust', "Good. So what's holding it up?", readings(0.3, 0.45, 0.35, 0.2, 0.35)),
    },
    {
      text: "I'm asking underwriting to prioritise your file today so the funds can be ready Monday.",
      reason: 'Contractor payment Monday. $18,000 loan in final underwriting.',
      sources: ['Transcript', 'Account'],
      reply: line('cust', "That's what I needed to hear.", readings(0.15, 0.2, 0.25, 0.05, 0.7)),
    },
  ],
  fallback: [
    {
      text: "I've read the conversation so far, so you won't need to repeat anything.",
      reason: 'Standard opener after a handoff.',
      sources: ['Transcript'],
      reply: line('cust', 'Okay, thank you.', readings(0.2, 0.25, 0.3, 0.1, 0.5)),
    },
    {
      text: "Let me confirm what I'm seeing on your account before we go further.",
      reason: 'Grounds the call in account data.',
      sources: ['Account'],
      reply: line('cust', 'Sure.', readings(0.15, 0.2, 0.25, 0.1, 0.6)),
    },
    {
      text: "I'll stay on the line until this is sorted.",
      reason: 'Reassurance when anxiety is elevated.',
      sources: ['Readings'],
      reply: line('cust', 'That helps.', readings(0.1, 0.15, 0.2, 0.05, 0.7)),
    },
  ],
};
