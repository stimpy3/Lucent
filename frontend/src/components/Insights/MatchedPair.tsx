'use client';

import { useMemo, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { LineChart } from '@/components/ui/LineChart/LineChart';
import { Modal } from '@/components/ui/Modal/Modal';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { callerName, clock } from '@/lib/desk';
import { advanceReplay, createReplayCall, isFinished } from '@/lib/sources/replay';

/** The two scripted takes in which the borrower says the same words. */
const TAKES = ['R-101', 'R-106'];

function playThrough(id: string) {
  let call = createReplayCall(REPLAY_SCRIPTS.find((s) => s.id === id)!);
  while (!isFinished(call)) call = advanceReplay(call);
  return call;
}

function Take({ id }: { id: string }) {
  const call = useMemo(() => playThrough(id), [id]);
  const said = call.lines.find((l) => l.speaker === 'cust')!;
  const record = call.records[said.at - 1];
  const heard = record.speech ? record : null;

  return (
    <div className="flex flex-col gap-2.5 rounded-lg border border-line p-3.5">
      <div className="text-xs font-semibold text-muted">
        {callerName(call)} · {call.title}
      </div>
      <p className="rounded-md bg-surface-sunken px-3 py-2 text-sm">
        “{said.text}”<span className="mt-0.5 block text-xs text-muted">{said.translation}</span>
      </p>
      {heard && (
        <div>
          <StateTag state={heard.reading.state} confidence={heard.reading.confidence} />
        </div>
      )}
      <p className="text-body">
        Action: <strong>{heard?.action}</strong>
      </p>
      <div>
        {call.latchedAt === null ? (
          <Tag>Call goes on</Tag>
        ) : (
          <Tag tone="alert">Locked to a person at {clock(call.latchedAt)}</Tag>
        )}
      </div>
      <LineChart
        label="Valence (−1 to 1)"
        points={call.records.map((r) => ({ t: r.t, value: r.speech ? r.valence : null }))}
        min={-1}
        max={1}
        seconds={call.records.length}
        shadeFrom={call.latchedAt}
        height={60}
      />
    </div>
  );
}

export function MatchedPairButton() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Button variant="outline" size="sm" onClick={() => setOpen(true)}>
        Same words, two outcomes
      </Button>
      {open && (
        <Modal className="max-w-180">
          <div className="flex flex-col gap-3 p-5 text-left">
            <div className="flex items-center gap-3">
              <h2 className="flex-1 text-lg font-extrabold">Same words, two outcomes</h2>
              <Button variant="outline" size="sm" onClick={() => setOpen(false)}>
                Close
              </Button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {TAKES.map((id) => (
                <Take key={id} id={id} />
              ))}
            </div>
            <p className="text-2xs text-muted">
              Scripted takes, not model readings. The real audio pair is played on the live line in file mode.
            </p>
          </div>
        </Modal>
      )}
    </>
  );
}
