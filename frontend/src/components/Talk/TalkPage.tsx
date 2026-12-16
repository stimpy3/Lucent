'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { Waveform } from '@/components/Dev/plots';
import { CallReport, type Report } from '@/components/Talk/CallReport';
import type { Flow } from '@/components/Talk/CallFlow';
import { CallSetup, type Lang } from '@/components/Talk/CallSetup';
import { TalkOverSwitch } from '@/components/Talk/TalkOverSwitch';
import { TalkPanel } from '@/components/Talk/TalkPanel';
import { TurnStrip, type Turn } from '@/components/Talk/TurnStrip';
import { Icon } from '@/components/ui/Icon/Icon';
import { Button } from '@/components/ui/Button/Button';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { get, post } from '@/lib/api';
import { useDevSession } from '@/lib/dev/use-dev-session';
import type { CallInfo, DevRecord } from '@/lib/dev/types';
import { hush, speak } from '@/lib/speak';
import { NOTICE } from '@/lib/states';

/** Waited after Ava's line, so its echo is not heard as the borrower. */
const ECHO_MS = 300;

interface Evading {
  question: string;
  why: string[];
}

interface Reply {
  text: string;
  line: string | null;
  audio?: string | null;
  tone: { speed: number } | null;
  latched: boolean;
  ended: boolean;
  reason: string;
  /** The rest comes from the Sarvam Ava only. */
  flow?: Flow | null;
  refused?: boolean;
  why?: string | null;
  evading?: Evading | null;
  explained?: string[];
  report?: Report | null;
}

interface Said {
  who: 'ava' | 'you' | 'desk';
  text: string;
  note?: string;
}

/** A spoken call with Ava: she asks, you answer aloud, the latch limits what she may say back. */
export function TalkPage() {
  const [lang, setLang] = useState<Lang>('hi');
  const [borrower, setBorrower] = useState('');
  const [log, setLog] = useState<Said[]>([]);
  const [pressure, setPressure] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [talkOver, setTalkOver] = useState(true);
  /** When this call was started, for its timer. */
  const [since, setSince] = useState<number | null>(null);
  const [evading, setEvading] = useState<Evading | null>(null);
  const [explained, setExplained] = useState<string[]>([]);
  /** How Ava got to her last line. */
  const [flow, setFlow] = useState<Flow | null>(null);
  /** What the call came to; shown once it is over. */
  const [report, setReport] = useState<Report | null>(null);
  const [closed, setClosed] = useState(false);
  const closeReport = useCallback(() => setClosed(true), []);
  /** The call is with a person: the pop-up waits for someone to take it. */
  const [toPerson, setToPerson] = useState(false);
  /** Why it went to a person. Set at once: a handoff from the words or a button brings no new reading. */
  const [handed, setHanded] = useState<string | null>(null);
  /** Set while a phone call is being followed; calling it stops the following. */
  const unfollow = useRef<(() => void) | null>(null);
  /** The phone call shown here, its seconds so far, and whether it is still going. null = a mic call. */
  const [phone, setPhone] = useState<{ id: string | null; records: DevRecord[]; live: boolean } | null>(null);
  const [ringError, setRingError] = useState<string | null>(null);
  const call = useRef<{
    info: CallInfo | null;
    over: boolean;
    busy: boolean;
    waiting: boolean;
    seen: number;
    noticed: boolean;
  }>({
    info: null,
    over: true,
    busy: false,
    waiting: false,
    seen: 0,
    noticed: false,
  });

  const { running, engine, records, error, backlog, wave, start, stop, mute } = useDevSession({
    onLost: () => void handOff('the connection was lost'),
  });

  /** Keeps the newest line of the conversation in view. */
  const end = useRef<HTMLLIElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' });
  }, [log]);

  useEffect(() => hush, []);
  useEffect(() => () => unfollow.current?.(), []);

  const add = useCallback((said: Said) => setLog((old) => [...old, said]), []);

  /** Ava speaks. The microphone is ignored meanwhile, unless the line may be cut off by speaking over it. */
  const say = useCallback(
    async (text: string, speed: number, audio?: string | null, note?: string, cuttable = false) => {
      const { current } = call;
      let cut = false;
      const stopHer = () => {
        cut = true;
        hush();
        setSpeaking(false);
      };
      mute(true, cuttable && talkOver ? stopHer : undefined);
      setSpeaking(true);
      add({ who: 'ava', text, note });
      await speak(text, speed, audio);
      if (!cut) {
        mute(true); // the line is over: nothing left to cut
        await new Promise((resolve) => setTimeout(resolve, ECHO_MS));
      }
      if (current.over || !current.info) return;
      await post(`calls/${current.info.id}/asked`).catch(() => {});
      mute(false);
      setSpeaking(false);
    },
    [add, mute, talkOver],
  );

  /** Final, whatever caused it: Ava stops, says one fixed line, and is never asked again. */
  const handOff = useCallback(
    async (reason: string) => {
      const { current } = call;
      const info = current.info;
      if (current.over || !info) return;
      current.over = true;
      setHanded(reason);
      mute(true);
      hush();
      setSpeaking(false);
      add({ who: 'ava', text: info.handoff, note: `locked to a person: ${reason}` });
      void speak(info.handoff, info.speed, info.handoff_audio);
      const done = await post<{ report?: Report | null }>(`calls/${info.id}/handoff`, { reason }).catch(
        () => null,
      );
      setToPerson(true);
      setReport(done?.report ?? null);
      void stop();
    },
    [add, mute, stop],
  );

  const answer = useCallback(async () => {
    const { current } = call;
    const info = current.info;
    if (!info) return;
    current.busy = true;
    current.waiting = false;
    setThinking(true);
    try {
      const reply = await post<Reply>(`calls/${info.id}/reply`);
      if (current.over) return;
      setFlow(reply.flow ?? null);
      setEvading(reply.evading ?? null);
      setExplained(reply.explained ?? []);
      if (reply.text) {
        const taken = reply.flow?.read_as?.replace('_', ' ');
        add({ who: 'you', text: reply.text, note: taken && `taken as: ${taken}` });
      }
      if (reply.latched) return void handOff(reply.reason);
      if (!reply.line) return;
      const note = reply.refused ? `pressure refused: ${reply.why}` : (reply.why ?? undefined);
      const speed = reply.tone?.speed ?? 1;
      if (reply.ended) {
        current.over = true;
        add({ who: 'ava', text: reply.line, note });
        // Not if another call has started meanwhile.
        void speak(reply.line, speed, reply.audio).then(
          () => call.current === current && setReport(reply.report ?? null),
        );
        void stop();
        return;
      }
      await say(reply.line, speed, reply.audio, note, true);
    } catch (e) {
      void handOff(`the agent could not answer. ${(e as Error).message}`);
    } finally {
      current.busy = false;
      setThinking(false);
    }
  }, [add, handOff, say, stop]);

  // Once the borrower has been quiet for a whole second (a short pause is not the end of a sentence),
  // after a long silence, and when the call locks.
  useEffect(() => {
    const { current } = call;
    const fresh = records.filter((r) => r.t > current.seen);
    if (!fresh.length) return;
    current.seen = fresh[fresh.length - 1].t;
    if (current.over) return;
    if (!current.noticed && fresh.some((r) => r.notice)) {
      current.noticed = true;
      add({ who: 'desk', text: NOTICE });
    }
    const locked = fresh.find((r) => r.latched);
    if (locked) return void handOff(locked.reason ?? 'safety latch');
    if (fresh.some((r) => r.speech)) current.waiting = true;
    const finished = current.waiting && !fresh[fresh.length - 1].speech;
    if (!current.busy && (finished || fresh.some((r) => r.red_flag === 'no_response'))) void answer();
  }, [records, answer, handOff, add]);

  /** Shows the phone call's conversation here. before: the phone call that was newest when Call was pressed. */
  const followPhone = (before: string | null) => {
    let id: string | null = null;
    let seen = 0;
    let heardSeconds = 0;
    let stopped = false;
    const tick = async () => {
      try {
        if (!id) {
          const newest = await get<{ id: string } | null>('calls/phone');
          if (newest && newest.id !== before) {
            id = newest.id;
            setLog([]);
            setPhone({ id, records: [], live: true });
          }
        } else {
          const news = await get<{
            records: DevRecord[];
            lines: { speaker: string; text: string }[];
            ended: boolean;
            flow?: Flow | null;
            evading?: Evading | null;
            explained?: string[];
            report?: Report | null;
          }>(`calls/${id}/follow?records=${heardSeconds}&lines=${seen}`);
          if (stopped) return;
          seen += news.lines.length;
          heardSeconds += news.records.length;
          setPhone((old) => old && { ...old, records: [...old.records, ...news.records], live: !news.ended });
          setFlow(news.flow ?? null);
          setEvading(news.evading ?? null);
          setExplained(news.explained ?? []);
          for (const line of news.lines)
            if (line.speaker === 'sys' && line.text.startsWith('Locked to a person: '))
              setHanded(line.text.slice('Locked to a person: '.length));
          for (const line of news.lines)
            add({
              who: line.speaker === 'cust' ? 'you' : line.speaker === 'ai' ? 'ava' : 'desk',
              text: line.text,
            });
          if (news.ended) return setReport(news.report ?? null);
        }
      } catch {
        // the backend is busy: ask again
      }
      if (!stopped) setTimeout(() => void tick(), 1000);
    };
    unfollow.current = () => {
      stopped = true;
    };
    void tick();
  };

  const begin = async () => {
    setRingError(null);
    // With the phone program running, Call rings the phone and this page follows it. Without it, the mic as before.
    unfollow.current?.();
    setPhone(null);
    setHanded(null);
    try {
      const before = (await get<{ id: string } | null>('calls/phone'))?.id ?? null;
      const { ringing } = await post<{ ringing: boolean }>('phone/ring', {
        borrower: borrower || null,
        lang,
      });
      if (ringing) {
        setReport(null);
        setClosed(false);
        setFlow(null);
        setEvading(null);
        setExplained([]);
        setPressure(false);
        setToPerson(false);
        setPhone({ id: null, records: [], live: false });
        setLog([{ who: 'desk', text: 'Ringing your phone. Answer it; the conversation appears here.' }]);
        return followPhone(before);
      }
    } catch (e) {
      return setRingError((e as Error).message);
    }
    hush();
    setReport(null);
    setClosed(false);
    setFlow(null);
    setToPerson(false);
    setLog([]);
    setEvading(null);
    setExplained([]);
    setPressure(false);
    setSpeaking(false);
    setSince(null);
    call.current = { info: null, over: true, busy: false, waiting: false, seen: 0, noticed: false };
    const info = await start({ save: true, borrower, lang }, true);
    if (!info) return;
    call.current.info = info;
    call.current.over = false;
    setSince(Date.now());
    await say(info.greeting, info.speed, info.audio);
  };

  const finish = () => {
    call.current.over = true;
    hush();
    setSpeaking(false);
    void stop();
  };

  const press = (on: boolean) => {
    setPressure(on);
    const id = phone ? phone.id : call.current.info?.id;
    if (id) void post(`calls/${id}/mode`, { pressure: on }).catch(() => {});
  };

  const shown = phone ? phone.records : records;
  const heard = shown.findLast((r) => r.speech && r.reading && !r.warming);
  const locked = shown.at(-1)?.latched ?? false;
  const talkedOver = shown.findLast((r) => r.talk_over)?.talk_over;
  const easing = shown.at(-1)?.easing;
  // `toPerson` waits for the backend; `locked` is known at once from the records.
  const turn: Turn =
    toPerson || handed || locked
      ? 'locked'
      : phone?.live
        ? 'listening'
        : !running
          ? since === null
            ? 'off'
            : 'over'
          : since === null
            ? 'connecting'
            : speaking
              ? 'speaking'
              : thinking
                ? 'thinking'
                : 'listening';

  return (
    <div className="mx-auto grid h-full w-full max-w-400 grid-cols-[minmax(0,2fr)_minmax(0,3fr)] grid-rows-[minmax(0,1fr)] gap-4">
      <div className="flex min-h-0 flex-col gap-3 overflow-y-auto [scrollbar-width:none]">
        <header className="flex flex-col gap-1">
          <h1 className="text-title font-extrabold tracking-tight">Talk to Ava</h1>
          <p className="text-xs text-muted">
            Speak, pause, and she answers. Words are saved with a ticket when the database is on; audio never
            is.
            {engine?.recognizer === 'Sarvam' && ' Your voice and words go to Sarvam to hear and answer you.'}
          </p>
        </header>

        <CallSetup
          borrower={borrower}
          onBorrower={setBorrower}
          lang={lang}
          onLang={setLang}
          running={running}
          onStart={() => void begin()}
          onStop={finish}
        />
        <TalkOverSwitch on={talkOver} onChange={setTalkOver} />

        <figure className="sticky top-0 z-10 flex flex-none flex-col gap-1.5 rounded-card bg-surface p-2 shadow-sm [&_canvas]:h-16">
          <TurnStrip turn={turn} since={since} />
          <Waveform samples={wave} />
          <figcaption className="text-2xs font-bold text-muted">Your mic, last 5 seconds</figcaption>
        </figure>

        <p className="flex flex-wrap items-center gap-1.5 text-xs" aria-live="polite">
          {heard?.reading && <StateTag state={heard.brief?.state ?? heard.reading.state} />}
          {locked && <Tag tone="alert">locked: a person takes over</Tag>}
          {evading && <Tag>possibly evading</Tag>}
          {talkedOver && <Tag>talked over Ava: {talkedOver}</Tag>}
          {easing && <Tag>talked over: no pressure</Tag>}
          {backlog > 2 && <Tag tone="alert">{backlog.toFixed(0)} s behind</Tag>}
          {engine && !engine.recognizer && <Tag tone="alert">speech recognition is off</Tag>}
        </p>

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
        {report && (
          <>
            <Button size="sm" variant="outline" className="self-start" onClick={() => setClosed(false)}>
              Call report
            </Button>
            {!closed && (
              <CallReport
                report={report}
                lockedBy={shown.findLast((r) => r.latched)?.reason ?? null}
                stuck={flow?.stuck ?? 0}
                onClose={closeReport}
                onTake={toPerson ? (note) => add({ who: 'desk', text: note }) : undefined}
              />
            )}
          </>
        )}
        {(error || ringError) && (
          <p role="alert" className="text-xs font-bold text-alert-ink">
            {error || ringError}
          </p>
        )}

        {log.length === 0 && !running && (
          <div className="rounded-card bg-surface p-4 text-xs text-muted">
            <p className="flex items-center gap-2 text-sm font-bold text-ink">
              <Icon name="message" className="text-accent-strong" />
              No call yet
            </p>
            <ol className="mt-2 flex list-inside list-decimal flex-col gap-1">
              <li>Pick who Ava calls, and Hindi or English.</li>
              <li>
                Press <b className="text-ink">Call</b> and allow the microphone.
              </li>
              <li>Answer aloud and pause. She replies.</li>
            </ol>
          </div>
        )}
        <ul className="flex flex-col gap-2" aria-label="Conversation">
          {log.map((said, i) => (
            <li
              key={i}
              className={
                said.who === 'ava'
                  ? 'enter max-w-[85%] self-start rounded-card bg-surface px-3.5 py-2.5'
                  : said.who === 'desk'
                    ? 'enter self-center rounded-full bg-angry-soft px-4 py-1.5 text-angry-ink'
                    : 'enter max-w-[85%] self-end rounded-card bg-accent-soft px-3.5 py-2.5'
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
        records={shown}
        flow={flow}
        running={running || !!phone?.live}
        pressure={pressure}
        onPressure={press}
        handed={handed}
        now={
          phone?.live
            ? 'on your phone'
            : !running
              ? 'not in a call'
              : speaking
                ? 'Ava is speaking'
                : thinking
                  ? 'reading your words'
                  : 'listening'
        }
      />
    </div>
  );
}
