'use client';

import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { ESCALATION } from '@/lib/guard';
import type { DevRecord } from '@/lib/dev/types';
import type { Action } from '@/types/desk';

interface Line {
  id: string;
  label: string;
  text: string;
  action: Action;
  asks: boolean;
}

/** Before anyone has spoken, nothing that presses for money may be said. */
function allowedNow(action: Action, record: DevRecord | undefined) {
  if (record?.latched) return action === 'hand off to a human';
  return record?.allowed ? record.allowed.includes(action) : !ESCALATION.includes(action);
}

interface Props {
  /** The newest second with speech: it says what the latch allows. */
  record?: DevRecord;
  running: boolean;
  speaking: string | null;
  onSay: (url: string, id: string, asks: boolean) => void;
}

/** The agent's fixed lines, made into audio beforehand by backend/scripts/render_voice.py. */
export function AgentVoice({ record, running, speaking, onSay }: Props) {
  const [lines, setLines] = useState<Line[] | null>(null);

  useEffect(() => {
    fetch('/voice/lines.json')
      .then((response) => (response.ok ? response.json() : []))
      .then(setLines)
      .catch(() => setLines([]));
  }, []);

  return (
    <section className="flex flex-col gap-2 rounded-card border border-line bg-surface p-3">
      <header className="flex items-baseline gap-2">
        <h2 className="text-sm font-bold">Ava speaks</h2>
        <p className="text-2xs text-muted">
          Synthetic voice, fixed lines. Your voice is not analysed while she talks. Blocked lines are greyed
          out.
        </p>
      </header>
      {lines?.length === 0 && (
        <p className="text-xs text-muted">No audio yet: run backend/scripts/render_voice.py.</p>
      )}
      <div className="flex flex-wrap gap-1.5">
        {lines?.map((line) => (
          <Button
            key={line.id}
            size="sm"
            variant={speaking === line.id ? 'secondary' : 'outline'}
            title={line.text}
            disabled={!running || !allowedNow(line.action, record)}
            onClick={() => onSay(`/voice/${line.id}.wav`, line.id, line.asks)}
            className="disabled:opacity-40"
          >
            {line.label}
          </Button>
        ))}
      </div>
    </section>
  );
}
