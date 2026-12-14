'use client';

import { useRef } from 'react';
import { Button } from '@/components/ui/Button/Button';

/** Every line must be true of this branch: check it against docs/ARCHITECTURE.md when the rules change. */
const SECTIONS: { title: string; points: string[] }[] = [
  {
    title: 'One gate for every action',
    points: [
      'Every action passes through the safety latch. Once it locks, the only action left is hand off to a human, and nothing reopens it for that call.',
      'It locks on 2 distressed or unsure seconds out of the last 3, or after 10 seconds of unusable audio. A lost connection, a failed reply or the Talk to a person button hands over too.',
      'Pressure opens only after 3 calm, confident seconds in a row, and never for a borrower recorded as vulnerable.',
      'Resigned, sudden calm after anger and no reply after Ava speaks are shown and block pressure, but do not lock the call. Whether they should is undecided.',
    ],
  },
  {
    title: 'Voice decides, words do not',
    points: [
      'The words are used for two things: Ava’s replies and tickets. They are heard on this laptop, or by Sarvam and Groq when their keys are set. They never reach the scores or the tone; they can only ask for a person, never unlock pressure.',
      'So asking for a person by voice does not hand the call over. It can only make a ticket for one; the button hands over at once.',
      'A borrower who calmly says they cannot pay can still get the persistent tone. The reply model is told not to push, which is an instruction, not a guarantee.',
    ],
  },
  {
    title: 'What a borrower’s profile changes',
    points: [
      'The matrix also reads the stored profile: age, broken promises, segment and the vulnerable mark. Never the transcript, and it never changes a score.',
      'Age 60 or more: Ava speaks more slowly. Two broken promises: firmer wording once pressure is open, and a latest pay date of 5 days, not 10. HNI: a person after 5 tense seconds in a row. Vulnerable: never pressure, no pay-by date.',
      'No profile opens pressure earlier or locks later than a call without one.',
      'Is it fair? Age and wealth do change the treatment: a priority customer reaches a person sooner than others would. Nobody gets less protection than the default.',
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
      'Ava says at the start that the call is assisted by AI. She does not ask for consent. A real deployment needs notice and consent under the DPDP Act, 2023 before any analysis.',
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
      'English only.',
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
        className="m-auto max-h-[calc(100vh-2.5rem)] w-[min(40rem,calc(100vw-2.5rem))] overflow-y-auto rounded-card bg-surface p-5 text-ink backdrop:bg-ink/55"
      >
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
      </dialog>
    </>
  );
}
