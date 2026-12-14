'use client';

import { CallSetup, type Lang } from '@/components/Talk/CallSetup';
import { CallReport, type Report } from '@/components/Talk/CallReport';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import type { Flow } from '@/components/Talk/CallFlow';
import { Waveform } from '@/components/Dev/plots';
import { TalkPanel } from '@/components/Talk/TalkPanel';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { useDevSession } from '@/lib/dev/use-dev-session';
import { RESIGNED_REASON } from '@/lib/states';

/** What Ava says: the fixed line it is based on, the words, and their audio when the backend made it. */
interface Spoken {
  line: string | null;
  say?: string;
  audio?: string | null;
  asks?: boolean;
  /** How fast to play it: slower for a tense or older borrower. */
  speed?: number;
}

interface Evading {
  question: string;
  why: string[];
}

interface Said {
  who: 'ava' | 'you' | 'desk';
  text: string;
  note?: string;
}

/** A spoken call with Ava: she asks, you answer aloud, the latch limits what she may say back. */
export function TalkPage() {
  const { running, engine, records, error, backlog, wave, speaking, start, stop, say, send } =
    useDevSession();
  const [lang, setLang] = useState<Lang>('hi');
  const [borrower, setBorrower] = useState(''); // '' = the plain demo customer
  /** The call is with a person: the pop-up waits for someone to take it. */
  const [toPerson, setToPerson] = useState(false);
  const [log, setLog] = useState<Said[]>([]);
  const [pressure, setPressure] = useState(false);
  const [thinking, setThinking] = useState(false);
  /** The payment question they keep dodging and why we say so; null until it is worth showing. */
  const [evading, setEvading] = useState<Evading | null>(null);
  const [mismatch, setMismatch] = useState<string | null>(null);
  /** How Ava got to her last line. */
  const [flow, setFlow] = useState<Flow | null>(null);
  /** Their questions Ava has already answered: asking one again is a dodge. */
  const [explained, setExplained] = useState<string[]>([]);
  /** What the call has come to so far; shown once it is over. */
  const [report, setReport] = useState<Report | null>(null);
  const [closed, setClosed] = useState(false); // the report pop-up
  const closeReport = useCallback(() => setClosed(true), []);
  /** Ava is done (ended or handed over): hang up when her line has played. */
  const [ending, setEnding] = useState(false);
  /** The last second already checked for a finished turn. */
  const seen = useRef(0);
  const greeted = useRef(false);
  /** The borrower has said something Ava has not answered. */
  const waiting = useRef(false);
  const handed = useRef(false);
  /** A reply is on its way. Only one at a time, or she can say the same thing twice. */
  const asking = useRef(false);

  /** Keeps the newest line of the conversation in view. */
  const end = useRef<HTMLLIElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' });
  }, [log]);

  const speak = useCallback(
    (spoken: Spoken, note?: string) => {
      const id = spoken.line;
      if (!id) return;
      setLog((old) => [...old, { who: 'ava', text: spoken.say ?? id, note }]);
      const url = spoken.audio ? `data:audio/wav;base64,${spoken.audio}` : `/voice/${id}.wav`;
      void say(url, id, spoken.asks ?? false, spoken.speed);
    },
    [say],
  );

  const latest = records.at(-1);
  const heard = records.findLast((r) => r.speech && r.reading);
  const locked = latest?.latched ?? false;

  // Ava opens the call once the backend has it: greeting, the consent notice ("say stop" hands off),
  // then the question about the payment. One line, so nothing cuts the notice off.
  useEffect(() => {
    if (!engine || !running || greeted.current) return;
    greeted.current = true;
    send<Spoken>(`open?lang=${lang}`)
      .then((answer) => answer && speak(answer))
      .catch((e: Error) => setLog((old) => [...old, { who: 'ava', text: e.message }]));
  }, [engine, running, lang, send, speak]);

  // Once the borrower has been quiet for a whole second (a short pause is not the end of a sentence),
  // and when the call locks, ask the backend what she says.
  useEffect(() => {
    const fresh = records.filter((r) => r.t > seen.current);
    if (!fresh.length) return;
    seen.current = fresh[fresh.length - 1].t;
    if (fresh.some((r) => r.speech)) waiting.current = true;
    const finished = waiting.current && !fresh[fresh.length - 1].speech;
    if (handed.current || asking.current || !(finished || fresh.some((r) => r.latched))) return;
    waiting.current = false;
    asking.current = true;
    setThinking(true);
    send<
      Spoken & {
        text?: string;
        why?: string;
        refused?: boolean;
        handoff?: boolean;
        evading?: Evading | null;
        mismatch?: string | null;
        explained?: string[];
        ended?: boolean;
        report?: Report;
        flow?: Flow;
      }
    >(`reply?lang=${lang}`)
      .then((answer) => {
        if (!answer?.line) return;
        handed.current = (answer.handoff || answer.ended) ?? false;
        setToPerson(answer.handoff ?? false);
        setReport(answer.report ?? null);
        setFlow(answer.flow ?? null);
        setEnding(handed.current); // confirmed, said goodbye or handed over: stop listening
        setEvading(answer.evading ?? null);
        if (answer.mismatch) setMismatch(answer.mismatch);
        setExplained(answer.explained ?? []);
        if (answer.text) {
          const taken = answer.flow?.read_as?.replace('_', ' ');
          setLog((old) => [...old, { who: 'you', text: answer.text!, note: taken && `taken as: ${taken}` }]);
        }
        speak(answer, answer.refused ? `pressure refused: ${answer.why}` : answer.why);
      })
      .catch((e: Error) => setLog((old) => [...old, { who: 'ava', text: e.message }]))
      .finally(() => {
        asking.current = false;
        setThinking(false);
      });
  }, [records, lang, send, speak]);

  useEffect(() => {
    if (ending && running && !speaking) stop();
  }, [ending, running, speaking, stop]);

  const begin = () => {
    setReport(null);
    setClosed(false);
    setFlow(null);
    setEnding(false);
    setToPerson(false);
    seen.current = 0;
    greeted.current = false;
    handed.current = false;
    waiting.current = false;
    asking.current = false;
    setLog([]);
    setEvading(null);
    setMismatch(null);
    setExplained([]);
    setPressure(false);
    void start(false, false, borrower || undefined);
  };

  const press = (on: boolean) => {
    setPressure(on);
    void send('mode', { pressure: on });
  };

  return (
    <main className="mx-auto grid h-full w-full max-w-400 grid-cols-[minmax(0,2fr)_minmax(0,3fr)] grid-rows-[minmax(0,1fr)] gap-4 py-3">
      <div className="flex min-h-0 flex-col gap-3 overflow-y-auto [scrollbar-width:none]">
        <header className="flex flex-col gap-1">
          <h1 className="text-lg font-extrabold">Talk to Ava</h1>
          <p className="text-xs text-muted">
            Speak, pause, and she answers. Words are saved with a ticket when the database is on; audio never
            is.
            {engine?.voice && ` Your voice and words go to ${engine.voice} to hear and answer you.`}
          </p>
        </header>

        <CallSetup
          borrower={borrower}
          onBorrower={setBorrower}
          lang={lang}
          onLang={setLang}
          running={running}
          onStart={begin}
          onStop={stop}
        />

        <figure className="sticky top-0 z-10 flex-none rounded-card border border-line bg-surface p-2 shadow-sm [&_canvas]:h-16">
          <figcaption className="text-2xs font-bold text-muted">
            Your mic, last 5 seconds{running ? '' : ' (off)'}
          </figcaption>
          <Waveform samples={wave} />
        </figure>

        <p className="flex flex-wrap items-center gap-1.5 text-xs" aria-live="polite">
          {heard?.reading && <StateTag state={heard.brief?.state ?? heard.reading.state} />}
          {locked && <Tag tone="alert">locked: a person takes over</Tag>}
          {evading && <Tag>possibly evading</Tag>}
          {mismatch && <Tag tone="alert">words say yes, voice does not</Tag>}
          {speaking && <Tag>Ava is speaking: you are not heard</Tag>}
          {thinking && <Tag>working out your words</Tag>}
          {backlog > 2 && <Tag tone="alert">{backlog.toFixed(0)} s behind</Tag>}
          {engine && !engine.recognizer && <Tag tone="alert">speech recognition is off</Tag>}
        </p>
        {heard?.brief?.state === 'resigned' && <p className="text-2xs text-muted">{RESIGNED_REASON}</p>}
        {mismatch && <p className="text-body">They {mismatch}.</p>}

        {evading && (
          <div className="text-2xs text-muted">
            <p>Not answering: {evading.question}</p>
            <ol className="list-inside list-decimal">
              {evading.why.map((reason, i) => (
                <li key={i}>{reason}</li>
              ))}
            </ol>
            <p>From the words, not the voice. It changes nothing in the call.</p>
          </div>
        )}
        {explained.length > 0 && (
          <p className="text-2xs text-muted">Ava has already answered: {explained.join(', ')}.</p>
        )}
        {report && (!running || handed.current) && (
          <>
            <Button size="sm" variant="outline" className="self-start" onClick={() => setClosed(false)}>
              Call report
            </Button>
            {!closed && (
              <CallReport
                report={report}
                lockedBy={records.findLast((r) => r.latched)?.reason ?? null}
                stuck={flow?.stuck ?? 0}
                onClose={closeReport}
                onTake={
                  toPerson ? (note) => setLog((old) => [...old, { who: 'desk', text: note }]) : undefined
                }
              />
            )}
          </>
        )}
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
              <p className="text-2xs font-bold text-muted">
                {said.who === 'ava' ? 'Ava' : said.who === 'desk' ? 'Desk' : 'You (as heard)'}
              </p>
              <p className="text-sm">{said.text}</p>
              {said.note && <p className="text-2xs text-muted">{said.note}</p>}
            </li>
          ))}
          <li ref={end} />
        </ul>
      </div>

      <TalkPanel
        records={records}
        flow={flow}
        running={running}
        pressure={pressure}
        onPressure={press}
        now={
          !running
            ? 'not in a call'
            : speaking
              ? 'Ava is speaking'
              : thinking
                ? 'reading your words'
                : 'listening'
        }
      />
    </main>
  );
}
