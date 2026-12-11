'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { SegmentedControl } from '@/components/ui/SegmentedControl/SegmentedControl';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { useDevSession } from '@/lib/dev/use-dev-session';

type Lang = 'hi' | 'en';

interface Line {
  id: string;
  text: string;
  asks: boolean;
}

interface Said {
  who: 'ava' | 'you';
  text: string;
  note?: string;
}

/** A spoken call with Ava: she asks, you answer aloud, the latch limits what she may say back. */
export function TalkPage() {
  const { running, engine, records, error, backlog, speaking, start, stop, say, send } = useDevSession();
  const [lang, setLang] = useState<Lang>('hi');
  const [lines, setLines] = useState<Line[]>([]);
  const [log, setLog] = useState<Said[]>([]);
  const [pressure, setPressure] = useState(false);
  const [thinking, setThinking] = useState(false);
  /** The last second already checked for a finished turn. */
  const seen = useRef(0);
  const greeted = useRef(false);
  /** The borrower has said something Ava has not answered. */
  const waiting = useRef(false);
  const handed = useRef(false);

  useEffect(() => {
    fetch('/voice/lines.json')
      .then((response) => (response.ok ? response.json() : []))
      .then(setLines)
      .catch(() => setLines([]));
  }, []);

  const speak = useCallback(
    (id: string, note?: string) => {
      const line = lines.find((l) => l.id === id);
      setLog((old) => [...old, { who: 'ava', text: line?.text ?? id, note }]);
      void say(`/voice/${id}.wav`, id, line?.asks ?? false);
    },
    [lines, say],
  );

  const latest = records.at(-1);
  const heard = records.findLast((r) => r.speech && r.reading);
  const locked = latest?.latched ?? false;

  // Ava opens the call once the backend has it: greeting, the consent notice ("say stop" hands off),
  // then the question about the payment. One line, so nothing cuts the notice off.
  useEffect(() => {
    if (!engine || !running || greeted.current) return;
    greeted.current = true;
    speak(`open_${lang}`);
  }, [engine, running, lang, speak]);

  // Once the borrower has been quiet for a whole second (a short pause is not the end of a sentence),
  // and when the call locks, ask the backend what she says.
  useEffect(() => {
    const fresh = records.filter((r) => r.t > seen.current);
    if (!fresh.length) return;
    seen.current = fresh[fresh.length - 1].t;
    if (fresh.some((r) => r.speech)) waiting.current = true;
    const finished = waiting.current && !fresh[fresh.length - 1].speech;
    if (handed.current || !(finished || fresh.some((r) => r.latched))) return;
    waiting.current = false;
    setThinking(true);
    send<{ line: string | null; text?: string; why?: string; refused?: boolean; handoff?: boolean }>(
      `reply?lang=${lang}`,
    )
      .then((answer) => {
        if (!answer?.line) return;
        handed.current = answer.handoff ?? false;
        if (answer.text) setLog((old) => [...old, { who: 'you', text: answer.text! }]);
        speak(answer.line, answer.refused ? `pressure refused: ${answer.why}` : answer.why);
      })
      .catch((e: Error) => setLog((old) => [...old, { who: 'ava', text: e.message }]))
      .finally(() => setThinking(false));
  }, [records, lang, send, speak]);

  const begin = () => {
    seen.current = 0;
    greeted.current = false;
    handed.current = false;
    waiting.current = false;
    setLog([]);
    setPressure(false);
    void start(false, false);
  };

  const press = (on: boolean) => {
    setPressure(on);
    void send('mode', { pressure: on });
  };

  // The latest word from the latch: a second of poor audio takes pressure away without a new reading.
  const allowed = records.findLast((r) => r.allowed)?.allowed;
  const allowsPressure = !locked && (allowed?.includes('push for payment today') ?? false);

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-3 overflow-y-auto p-4">
      <header className="flex flex-col gap-1">
        <h1 className="text-lg font-extrabold">Talk to Ava</h1>
        <p className="text-xs text-muted">
          Speak, pause, and she answers. What you say only chooses her line; how you sound decides what she may
          do. Nothing is saved.
        </p>
      </header>

      <div className="flex flex-wrap items-center gap-2">
        <SegmentedControl
          options={[
            { id: 'hi', label: 'Hindi' },
            { id: 'en', label: 'English' },
          ]}
          value={lang}
          onChange={setLang}
        />
        <Button size="sm" onClick={running ? stop : begin}>
          {running ? 'End call' : 'Start call'}
        </Button>
        <Button
          size="sm"
          variant={pressure ? 'secondary' : 'outline'}
          disabled={!running}
          onClick={() => press(true)}
          className="disabled:opacity-40"
        >
          Pressure more
        </Button>
        <Button
          size="sm"
          variant="outline"
          disabled={!running || !pressure}
          onClick={() => press(false)}
          className="disabled:opacity-40"
        >
          Calm down
        </Button>
      </div>

      <p className="flex flex-wrap items-center gap-1.5 text-xs" aria-live="polite">
        {heard?.reading && <StateTag state={heard.brief?.state ?? heard.reading.state} />}
        {locked && <Tag tone="alert">locked: a person takes over</Tag>}
        {pressure && !allowsPressure && <Tag>pressure asked for, not allowed</Tag>}
        {pressure && allowsPressure && <Tag tone="accent">pressure allowed</Tag>}
        {speaking && <Tag>Ava is speaking: you are not heard</Tag>}
        {thinking && <Tag>working out your words</Tag>}
        {backlog > 2 && <Tag tone="alert">{backlog.toFixed(0)} s behind</Tag>}
        {engine && !engine.recognizer && <Tag tone="alert">speech recognition is off</Tag>}
      </p>
      {error && <p className="text-xs font-bold text-alert-ink">{error}</p>}

      <ul className="flex flex-col gap-2" aria-label="Conversation">
        {log.map((said, i) => (
          <li
            key={i}
            className={
              said.who === 'ava'
                ? 'max-w-[85%] self-start rounded-card border border-line bg-surface p-2.5'
                : 'max-w-[85%] self-end rounded-card bg-accent-soft p-2.5'
            }
          >
            <p className="text-2xs font-bold text-muted">{said.who === 'ava' ? 'Ava' : 'You (as heard)'}</p>
            <p className="text-sm">{said.text}</p>
            {said.note && <p className="text-2xs text-muted">{said.note}</p>}
          </li>
        ))}
      </ul>
    </main>
  );
}
