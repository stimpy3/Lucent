'use client';

import { useRef } from 'react';
import { Button } from '@/components/ui/Button/Button';

/** Every line must be true of this branch: check it against docs/ARCHITECTURE.md when the rules change. */
const SECTIONS: { title: string; points: string[] }[] = [
  {
    title: 'One gate for every action',
    points: [
      'Every action passes through the safety latch. Once it locks, the only action left is hand off to a human, and nothing reopens it for that call.',
      'It locks on 3 clearly distressed seconds (70% or more) out of the last 5, or after 10 seconds of unusable audio. With the notice switch on, 3 distressed seconds tell a person first and the lock needs 6 of the last 8. A lost connection, a failed reply or the Talk to a person button hands over too.',
      'Pressure opens only after 5 calm, confident seconds in a row, and never for a borrower recorded as vulnerable.',
      'You can talk over Ava. Doing it twice in a minute makes her gentler and closes pressure; it never hands a call over by itself. It is judged by timing, not words.',
      'One distressed second ends pressure for the rest of the call, however calm the voice sounds afterwards. No deadline is offered either.',
      'Resigned, sudden calm after anger and no reply after Ava speaks are shown and block pressure, but do not lock the call. Whether they should is undecided.',
    ],
  },
  {
    title: 'Voice decides, words do not',
    points: [
      'The words are used for Ava’s replies and for tickets. They never reach the scores or the tone, and they never unlock pressure.',
      'Words can send a call to a person: with the Sarvam Ava, asking to stop or for a person, or refusing the latest date, hands it over. With the offline Ava they can only make a ticket for one.',
      'With a Sarvam key set, the borrower’s audio and words go to Sarvam, and the words to Groq if its key is set. Without keys, everything stays on this laptop.',
      'A borrower who calmly says they cannot pay can still get the persistent tone. The reply model is told not to push, which is an instruction, not a guarantee.',
    ],
  },
  {
    title: 'What a borrower’s profile changes',
    points: [
      'The matrix also reads the stored profile: age, broken promises, segment and the vulnerable mark. Never the transcript, and it never changes a score.',
      'Age 60 or more: Ava speaks more slowly. Two broken promises: firmer wording once pressure is open, and a latest pay date of 5 days, not 10. A priority-customer rule exists in the code and is switched off. Vulnerable: never pressure, no pay-by date.',
      'No profile opens pressure earlier or locks later than a call without one.',
      'Is it fair? Age and past broken promises do change the pace and wording. Nobody gets less protection than the default.',
    ],
  },
  {
    title: 'What a state is',
    points: [
      'An estimate from the sound of a voice. It is not proof of what someone feels.',
      'Calm, angry and distressed come from the model. Stressed and resigned are rules on the borrower’s own normal, with untuned thresholds.',
    ],
  },
  {
    title: 'Consent and data',
    points: [
      'Ava says at the start that the call is assisted by AI. The Sarvam Ava adds that it is recorded and analysed, and to say stop to object. That is notice, not consent: a real deployment needs consent under the DPDP Act, 2023 before any analysis.',
      'Live calls on Chats save what was said, one row of readings a second and the ticket, in a database on this laptop. Audio is never saved.',
      'Borrowers and amounts are made up, and the person who takes over is simulated.',
    ],
  },
  {
    title: 'Known limits',
    points: [
      'Distress that sounds calm can be missed.',
      'The training data is largely acted, and is not from collection calls.',
      'People differ: one person’s normal voice can sound like another’s distress.',
      'Ava speaks Hindi only with a Sarvam key. The voice model’s accuracy differs by language and is poor on languages it never heard.',
    ],
  },
];

export function EthicsNote() {
  const dialog = useRef<HTMLDialogElement | null>(null);

  return (
    <>
      <Button variant="outline" onClick={() => dialog.current?.showModal()}>
        Ethics &amp; fairness
      </Button>
      <dialog
        ref={dialog}
        aria-labelledby="ethics-title"
        onClick={(e) => e.target === e.currentTarget && dialog.current?.close()}
        className="m-auto max-h-[calc(100vh-2.5rem)] w-[min(40rem,calc(100vw-2.5rem))] overflow-y-auto rounded-card bg-surface p-0 text-ink backdrop:bg-ink/55"
      >
        <div className="p-5">
          <div className="flex items-center gap-3">
            <h2 id="ethics-title" className="mr-auto text-lg font-extrabold">
              Ethics and fairness
            </h2>
            <Button variant="outline" size="sm" onClick={() => dialog.current?.close()}>
              Close
            </Button>
          </div>
          {SECTIONS.map(({ title, points }) => (
            <section key={title} className="mt-3.5">
              <h3 className="mb-1 text-sm font-bold">{title}</h3>
              <ul className="list-disc pl-5 text-body leading-snug">
                {points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      </dialog>
    </>
  );
}
