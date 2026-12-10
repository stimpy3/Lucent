import { BRAND } from '@/config';
import { line, readings } from '@/lib/script';
import type { CustomerId, ScriptLine } from '@/types';

export const CALL_SCRIPTS: Record<CustomerId, ScriptLine[]> = {
  okafor: [
    line('sys', 'Call connected · verified by voice ID + date of birth'),
    line(
      'ai',
      `Good afternoon, Margaret, this is Ava from ${BRAND.name} Bank. I see you're calling about a card transaction. How can I help?`,
    ),
    line(
      'cust',
      "Yes. The charge for twelve hundred dollars from Meridian Electronics. I called about it on Monday and was told it'd be reversed in 48 hours. It's Thursday.",
      readings(0.35, 0.45, 0.4, 0.1, 0.25),
    ),
    line(
      'ai',
      "I'm sorry about that. I can see dispute DSP-20931 opened on Monday for $1,284.60. It's with our card disputes team and still under review.",
    ),
    line(
      'cust',
      'Under review. That is what I was told Monday. My rent comes out tomorrow and that money is gone from my checking.',
      readings(0.5, 0.6, 0.55, 0.1, 0.15),
    ),
    line(
      'ai',
      'I understand. I can offer a provisional credit while the dispute is reviewed. Would you like me to check eligibility?',
    ),
    line(
      'cust',
      "Check eligibility? I've banked with you for fourteen years. Just put the money back.",
      readings(0.64, 0.74, 0.45, 0.1, 0.1),
    ),
    line('ai', "I'll check now. One moment, please."),
    line('sys', 'Provisional credit: needs specialist approval (amount over $1,000)'),
    line('ai', "Margaret, because the amount is over $1,000, I'll need a specialist to approve the credit."),
    line(
      'cust',
      "So nobody can do anything. This is the third time I'm explaining this. I want to talk to a person, not a machine.",
      readings(0.88, 0.92, 0.4, 0.15, 0.05),
      { asksForHuman: true },
    ),
    line(
      'ai',
      "Of course. I'm connecting you to a disputes specialist now, and I'll pass along everything so you don't have to repeat it.",
    ),
  ],
  brennan: [
    line('sys', 'Call connected · verified by one-time passcode'),
    line('ai', 'Hi Tom, this is Ava. Are you calling about your loan application LN-55120?'),
    line(
      'cust',
      'Yeah. Someone was supposed to call me back Wednesday. Nobody did.',
      readings(0.35, 0.5, 0.3, 0.1, 0.2),
    ),
    line(
      'ai',
      "I'm sorry. The application is in final underwriting. There's a note that income verification was pending.",
    ),
    line('cust', 'I uploaded my pay stubs twice.', readings(0.45, 0.62, 0.3, 0.25, 0.15)),
    line('ai', 'I can see one upload on 3 December. Let me check whether the second came through.'),
    line(
      'cust',
      'This is ridiculous. I need the money for a contractor on Monday.',
      readings(0.55, 0.72, 0.45, 0.1, 0.1),
    ),
  ],
  natarajan: [
    line('sys', 'Call connected · verified by voice ID'),
    line(
      'ai',
      'Hi Priya, this is Ava. I see you reported your card lost yesterday in Lisbon. How can I help?',
    ),
    line(
      'cust',
      "The replacement hasn't arrived and I fly to Porto tomorrow morning.",
      readings(0.15, 0.35, 0.72, 0.2, 0.2),
    ),
    line(
      'ai',
      'The courier shows it out for delivery to your hotel today. I can also set up a virtual card in your app right now.',
    ),
    line('cust', 'A virtual card, yes please. Will it work at hotels?', readings(0.1, 0.25, 0.55, 0.3, 0.35)),
    line('ai', 'It works anywhere contactless is accepted, and for online bookings.'),
  ],
  ferreira: [
    line('sys', 'Call connected · verified by date of birth + SSN last 4'),
    line('ai', 'Hi Luis, this is Ava. I see your online banking is locked. I can help with that.'),
    line(
      'cust',
      "It says I need to verify something but the link doesn't do anything.",
      readings(0.2, 0.4, 0.3, 0.65, 0.2),
    ),
    line(
      'ai',
      "The lock is from an ID check. You'll need to upload a photo ID. I'll text you a new secure link.",
    ),
    line(
      'cust',
      "Do I take a photo or scan it? I don't have a scanner.",
      readings(0.1, 0.3, 0.25, 0.58, 0.3),
    ),
    line('ai', 'A phone photo is fine. Make sure all four corners are visible.'),
  ],
  reyes: [
    line('sys', 'Call connected · verified by voice ID'),
    line('ai', 'Hi Daniel, this is Ava. Are you calling about your mortgage pre-approval?'),
    line('cust', 'Yes, I want to lock the 6.125% rate before it moves.', readings(0.05, 0.1, 0.2, 0.1, 0.7)),
    line('ai', 'You can lock for 45 or 60 days. The 60-day lock adds 0.125 points.'),
    line('cust', '45 is enough. We close on the 20th.', readings(0.03, 0.05, 0.15, 0.05, 0.8)),
  ],
  tanaka: [
    line('sys', 'Call connected · verified by one-time passcode'),
    line('ai', 'Hello Aiko, this is Ava. How can I help today?'),
    line(
      'cust',
      'I need to send a wire of $40,000 but the app says my limit is $25,000.',
      readings(0.1, 0.2, 0.25, 0.2, 0.55),
    ),
    line('ai', 'Your daily wire limit is $25,000. I can raise it for 24 hours after a security check.'),
    line('cust', "Okay. What's the check?", readings(0.05, 0.1, 0.2, 0.15, 0.65)),
  ],
  matsuda: [
    line('sys', 'Call connected · verified by voice ID'),
    line('ai', 'Hi Helen, this is Ava. How can I help?'),
    line(
      'cust',
      "I was charged two overdraft fees on the same day. I'd like at least one back.",
      readings(0.25, 0.45, 0.15, 0.1, 0.4),
    ),
    line('ai', "I can see two $35 fees on 8 December. I've refunded the second one; it posts tonight."),
    line('cust', 'Thank you. And the first one?', readings(0.15, 0.3, 0.1, 0.1, 0.5)),
  ],
  whitfield: [
    line('sys', 'Call connected · verified by voice ID'),
    line('ai', 'Hi Grace, this is Ava. How can I help?'),
    line(
      'cust',
      'My father passed last month. I need to close his accounts.',
      readings(0.05, 0.1, 0.55, 0.2, 0.3),
    ),
    line('sys', 'Bereavement detected · routed to Sam Kowalski without waiting for escalation'),
    line(
      'agent',
      "I'm very sorry for your loss, Grace. I'm Sam, and I'll take care of this with you.",
      null,
      { by: 'Sam Kowalski' },
    ),
    line(
      'cust',
      "Thank you. I have the death certificate but it isn't certified.",
      readings(0.05, 0.1, 0.45, 0.3, 0.35),
    ),
  ],
};
