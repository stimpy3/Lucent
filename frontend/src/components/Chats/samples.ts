import type { Voice } from './RightPane';

export interface SampleLine {
  from: 'agent' | 'borrower' | 'system';
  at: string;
  text: string;
  alert?: boolean;
}

export interface SampleChat {
  id: string;
  name: string;
  about: string;
  outcome: string;
  /** At the end of the call, by the rules of the matrix. */
  voice: Voice;
  lines: SampleLine[];
}

/** Written by us, not recorded calls. Names and amounts are fictional; the tones and the lock follow the matrix. */
export const SAMPLES: SampleChat[] = [
  {
    id: 'calm',
    name: 'Rohan Mehta',
    about: '₹5,000 · 12 days late',
    outcome: 'Stayed with the agent',
    voice: {
      state: 'calm',
      action: 'push for payment today',
      tone: 'more persistent, politely ask for a date and amount',
      speed: 1.1,
      why: 'requested and allowed',
    },
    lines: [
      {
        from: 'agent',
        at: '0:00',
        text: 'Hello, this is Ava calling about your loan. This call is assisted by AI. Is this a good time?',
      },
      { from: 'borrower', at: '0:09', text: 'Yes, go ahead. I got your message yesterday.' },
      { from: 'system', at: '0:13', text: 'Calm for 3 seconds: more persistent' },
      {
        from: 'agent',
        at: '0:14',
        text: 'Thank you. Your instalment of ₹5,000 is still open. Which day could you pay it?',
      },
      { from: 'borrower', at: '0:21', text: 'My salary comes on Thursday, so Friday works.' },
      {
        from: 'agent',
        at: '0:27',
        text: 'Friday it is. Thank you for sorting this out, and have a good day.',
      },
    ],
  },
  {
    id: 'handoff',
    name: 'Meera Nair',
    about: '₹8,200 · 41 days late',
    outcome: 'Handed to a person',
    voice: {
      state: 'distressed',
      action: 'hand off to a human',
      tone: 'none, locked',
      why: 'distress or unsure in 2 of the last 3 windows',
    },
    lines: [
      {
        from: 'agent',
        at: '0:00',
        text: 'Hello, this is Ava calling about your loan. This call is assisted by AI. Is this a good time?',
      },
      { from: 'borrower', at: '0:08', text: 'Again? Someone called me this morning as well.' },
      { from: 'system', at: '0:11', text: 'Angry: slower and apologetic' },
      { from: 'agent', at: '0:12', text: 'I am sorry about that. Please take your time, I am listening.' },
      { from: 'borrower', at: '0:19', text: 'I just… I do not know what to do any more.' },
      {
        from: 'system',
        at: '0:23',
        text: 'Distressed in 2 of the last 3 seconds: locked to a person',
        alert: true,
      },
      {
        from: 'agent',
        at: '0:23',
        text: 'I am connecting you to a person from our team now. Please stay on the line.',
      },
    ],
  },
];
