'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { LIVE_API } from '@/lib/sources/live';
import { concat, openMic, SAMPLE_RATE } from './mic';
import type { DevEngine, DevRecord } from './types';

const SEND_SAMPLES = SAMPLE_RATE / 2;
const MAX_SEND_SAMPLES = SAMPLE_RATE * 30;
/** Audio kept for the waveform. */
const SHOWN_SAMPLES = SAMPLE_RATE * 5;
/** Seconds of results kept for the timeline. */
const KEPT_RECORDS = 300;

async function post<T>(path: string, body?: Float32Array<ArrayBuffer> | object): Promise<T> {
  const json = body !== undefined && !ArrayBuffer.isView(body);
  const response = await fetch(`${LIVE_API}/${path}`, {
    method: 'POST',
    headers: json ? { 'Content-Type': 'application/json' } : undefined,
    body: json ? JSON.stringify(body) : (body as Float32Array<ArrayBuffer> | undefined),
  });
  const text = await response.text();
  if (!response.ok) {
    if (response.status === 502) throw new Error('The backend is not running.');
    throw new Error(`${response.status}: ${text}`);
  }
  return JSON.parse(text) as T;
}

/** Microphone in, per-second pipeline records out. */
export function useDevSession() {
  const [running, setRunning] = useState(false);
  const [engine, setEngine] = useState<DevEngine | null>(null);
  const [records, setRecords] = useState<DevRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  /** Seconds of audio waiting to be processed: grows when the model is slower than real time. */
  const [backlog, setBacklog] = useState(0);
  const wave = useRef(new Float32Array(SHOWN_SAMPLES));
  const close = useRef<(() => void) | null>(null);
  /** The agent's line that is playing. Nothing is analysed meanwhile, so it is never read as the speaker. */
  const [speaking, setSpeaking] = useState<string | null>(null);
  const muted = useRef(false);
  const player = useRef<HTMLAudioElement | null>(null);
  /** The backend's id for this session's call. */
  const callId = useRef<string | null>(null);
  /** Changes on every start and stop, so late replies from an old run are dropped. */
  const run = useRef(0);

  const stop = useCallback(() => {
    run.current++;
    player.current?.pause();
    muted.current = false;
    setSpeaking(null);
    close.current?.();
    close.current = null;
    if (callId.current) post(`calls/${callId.current}/stop`).catch(() => {});
    callId.current = null;
    setRunning(false);
  }, []);

  useEffect(() => stop, [stop]);

  const start = useCallback(
    async (pushy: boolean, vulnerable: boolean, borrower?: string) => {
      stop();
      const id = run.current;
      setRunning(true);
      setError(null);
      setRecords([]);
      setEngine(null);
      setBacklog(0);
      wave.current.fill(0);

      let pending: Float32Array[] = [];
      let queued = 0;
      let sending = false;
      let ready = false;

      const send = async () => {
        if (id !== run.current || sending || !ready || queued < SEND_SAMPLES) return;
        sending = true;
        const all = concat(pending);
        const rest = all.slice(MAX_SEND_SAMPLES);
        pending = rest.length ? [rest] : [];
        queued = rest.length;
        try {
          const reply = await post<{ records: DevRecord[] }>(`calls/${callId.current}/audio`, all.slice(0, MAX_SEND_SAMPLES));
          if (id !== run.current) return;
          if (reply.records.length) setRecords((old) => [...old, ...reply.records].slice(-KEPT_RECORDS));
          setBacklog(queued / SAMPLE_RATE);
        } catch (e) {
          ready = false;
          if (id === run.current) setError((e as Error).message);
        } finally {
          sending = false;
        }
        void send();
      };

      try {
        const closeMic = await openMic((chunk) => {
          const buffer = wave.current;
          buffer.copyWithin(0, chunk.length);
          buffer.set(chunk, buffer.length - chunk.length);
          if (!ready || muted.current) return;
          pending.push(chunk);
          queued += chunk.length;
          void send();
        });
        if (id !== run.current) return closeMic();
        close.current = closeMic;
      } catch (e) {
        if (id !== run.current) return;
        setRunning(false);
        setError(`No microphone: ${(e as Error).message}`);
        return;
      }

      // The waveform runs even if the backend is down.
      try {
        const flags = new URLSearchParams();
        if (pushy) flags.set('pushy', '1');
        if (vulnerable) flags.set('vulnerable', '1');
        if (borrower) flags.set('borrower', borrower);
        const info = await post<DevEngine & { id: string }>(`calls?${flags}`);
        if (id !== run.current) return;
        callId.current = info.id;
        setEngine(info);
        ready = true;
      } catch (e) {
        if (id === run.current) setError((e as Error).message);
      }
    },
    [stop],
  );

  /** Plays one of the agent's lines. After a question, the backend is told silence now counts. */
  const say = useCallback(async (url: string, id: string, asks: boolean, speed = 1) => {
    player.current?.pause();
    const audio = new Audio(url);
    audio.defaultPlaybackRate = speed;
    player.current = audio;
    muted.current = true;
    setSpeaking(id);
    const done = () => {
      if (player.current !== audio) return;
      muted.current = false;
      setSpeaking(null);
    };
    audio.onended = () => {
      done();
      if (asks && callId.current) post(`calls/${callId.current}/asked`).catch((e: Error) => setError(e.message));
    };
    try {
      await audio.play();
    } catch (e) {
      done();
      setError(`Could not play the line: ${(e as Error).message}`);
    }
  }, []);

  /** A request about this session's call, such as `reply` or `mode`. Null when there is none. */
  const send = useCallback(
    <T,>(path: string, body?: object) =>
      callId.current ? post<T>(`calls/${callId.current}/${path}`, body) : Promise.resolve(null as T | null),
    [],
  );

  return { running, engine, records, error, backlog, wave, speaking, start, stop, say, send };
}
