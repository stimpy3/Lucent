'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Modal } from '@/components/ui/Modal/Modal';

const SECTIONS: { title: string; points: string[] }[] = [
  {
    title: 'One gate for every action',
    points: [
      'Every action passes through the safety latch. Once distress is detected, the only action left is hand off to a human, and nothing reopens it for that call.',
      'Before that, pressure opens only after 3 calm, confident readings in a row, and never for a vulnerable borrower.',
      'A missing or unreadable reading counts against the call: two bad readings in the last three, or a dropped connection, and it goes to a person.',
      'Poor audio is skipped, with no pressure while it lasts; about 10 seconds of it goes to a person.',
      'Resigned, sudden calm after anger and no reply to a question are shown and block pressure, but do not lock the call. Whether they should is undecided.',
    ],
  },
  {
    title: 'What a state is',
    points: [
      'An estimate from the sound of a voice. It is not proof of what someone feels.',
      'Calm, angry and distressed come from the model. Stressed and resigned are rules on the borrower’s own normal, with untuned thresholds.',
      'Evasive is counted as stressed, and cooperative as calm.',
    ],
  },
  {
    title: 'Consent and data',
    points: [
      'Emotion read from a voice is personal data and should be treated as sensitive. A real deployment needs notice and consent under the DPDP Act, 2023 before any analysis.',
      'Borrowers here are fictional. The live line has no consent step.',
      'The demo server saves each run’s readings on its own machine. Microphone runs also save the audio.',
    ],
  },
  {
    title: 'Known limits',
    points: [
      'Distress that sounds calm can be missed.',
      'The training data is largely acted, and is not from collection calls.',
      'People differ: one person’s normal voice can sound like another’s distress.',
      'The collector tone flag is scripted. No model detects it.',
    ],
  },
];

export function EthicsNote() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Button variant="outline" onClick={() => setOpen(true)} className="h-9.5">
        Ethics &amp; fairness
      </Button>
      {open && (
        <Modal className="flex max-h-full max-w-160 flex-col">
          <div className="flex items-center gap-3 px-5 pt-4">
            <h2 className="flex-1 text-lg font-extrabold">Ethics and fairness</h2>
            <Button variant="outline" size="sm" onClick={() => setOpen(false)}>
              Close
            </Button>
          </div>
          <div className="flex min-h-0 flex-col gap-3.5 overflow-auto p-5">
            {SECTIONS.map((section) => (
              <section key={section.title}>
                <h3 className="mb-1 text-sm font-bold">{section.title}</h3>
                <ul className="list-disc pl-5 text-body leading-snug">
                  {section.points.map((point) => (
                    <li key={point}>{point}</li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
        </Modal>
      )}
    </>
  );
}
