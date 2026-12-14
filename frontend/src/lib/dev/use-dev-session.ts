'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { API } from '@/config';
import { post } from '@/lib/api';
import type { Ticket } from '@/lib/tickets';
import { concat, KEPT_PIECES, openFile, openMic, SAMPLE_RATE, speakingLevel, stopDetector } from './mic';
import type { CallInfo, DevEngine, DevRecord } from './types';

const SEND_SAMPLES = SAMPLE_RATE / 2;
const MAX_SEND_SAMPLES = SAMPLE_RATE * 30;
/** Audio kept for the waveform. */
const SHOWN_SAMPLES = SAMPLE_RATE * 5;
/** Seconds of results kept for the timeline. */
const KEPT_RECORDS = 300;

interface CallOptions {
  /** The agent keeps wanting to ask for payment; the latch decides. */
  pushy?: boolean;
  vulnerable?: boolean;
  /** Keep this call in the database. */
  save?: boolean;
  /** Whose profile to use. */
  borrower?: string;
  /** The Sarvam Ava's language. */
  lang?: 'hi' | 'en';
}

interface Listeners {
  /** Every second, as it arrives. */
  onRecord?: (record: DevRecord) => void;
  /** The backend stopped answering. */
  onLost?: () => void;
}

/** Microphone (or, on Dev, a recorded file) in, per-second pipeline records out. Used by Dev and by the live call. */
export function useDevSession(listeners: Listeners = {}) {
  const [running, setRunning] = useState(false);
  const [engine, setEngine] = useState<DevEngine | null>(null);
  const [records, setRecords] = useState<DevRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  /** Seconds of audio waiting to be processed: grows when the model is slower than real time. */
  const [backlog, setBacklog] = useState(0);
  const wave = useRef(new Float32Array(SHOWN_SAMPLES));
  const close = useRef<(() => void) | null>(null);
  /** Nothing is analysed while the agent speaks, so its voice is never read as the borrower's. */
  const muted = useRef(false);
  /** How loud this call's borrower speaks, which sets what counts as talking over Ava. */
  const voice = useRef(speakingLevel());
  /** Set while Ava says a line that may be cut off. */
  const cutting = useRef<{
    loud: (chunk: Float32Array) => boolean;
    stop: () => void;
    held: Float32Array[];
  } | null>(null);
  const latest = useRef(listeners);
  useEffect(() => {
    latest.current = listeners;
  });
  /** The backend's id for this session's call. */
  const callId = useRef<string | null>(null);
  /** Changes on every start and stop, so late replies from an old run are dropped. */
  const run = useRef(0);

  /** Ends the call. Returns the ticket it left, or null if none was saved. */
  const stop = useCallback(async () => {
    run.current++;
    close.current?.();
    close.current = null;
    const id = callId.current;
    callId.current = null;
    setRunning(false);
    if (!id) return null;
    return post<{ ticket: Ticket | null }>(`calls/${id}/stop`).then(
      ({ ticket }) => ticket,
      () => null,
    );
  }, []);

  useEffect(() => {
    // A closed tab never unmounts, so the call is ended from here.
    const leave = () => {
      if (callId.current) navigator.sendBeacon(`${API}/calls/${callId.current}/stop`);
    };
    window.addEventListener('pagehide', leave);
    return () => {
      window.removeEventListener('pagehide', leave);
      void stop();
    };
  }, [stop]);

  const start = useCallback(
    async (options: CallOptions, startMuted = false, file?: File): Promise<CallInfo | null> => {
      void stop();
      const id = run.current;
      muted.current = startMuted;
      voice.current = speakingLevel();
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
      /** A file has been played to its end: the call stops once its audio is sent. */
      let played = false;

      const send = async () => {
        if (id !== run.current || sending || !ready) return;
        if (queued < SEND_SAMPLES) {
          if (played) void stop();
          return;
        }
        sending = true;
        const all = concat(pending);
        const rest = all.slice(MAX_SEND_SAMPLES);
        pending = rest.length ? [rest] : [];
        queued = rest.length;
        try {
          const reply = await post<{ records: DevRecord[] }>(
            `calls/${callId.current}/audio`,
            all.slice(0, MAX_SEND_SAMPLES),
          );
          if (id !== run.current) return;
          if (reply.records.length) setRecords((old) => [...old, ...reply.records].slice(-KEPT_RECORDS));
          reply.records.forEach((record) => latest.current.onRecord?.(record));
          setBacklog(queued / SAMPLE_RATE);
        } catch (e) {
          ready = false;
          if (id === run.current) {
            setError((e as Error).message);
            latest.current.onLost?.();
          }
        } finally {
          sending = false;
        }
        void send();
      };

      const queue = (chunks: Float32Array[]) => {
        for (const chunk of chunks) {
          pending.push(chunk);
          queued += chunk.length;
        }
        void send();
      };

      const hear = (chunk: Float32Array) => {
        const buffer = wave.current;
        buffer.copyWithin(0, chunk.length);
        buffer.set(chunk, buffer.length - chunk.length);
        if (!ready) return;
        if (!muted.current) {
          voice.current.learn(chunk);
          return queue([chunk]);
        }
        const cut = cutting.current;
        if (!cut) return;
        cut.held = [...cut.held.slice(1 - KEPT_PIECES), chunk];
        if (!cut.loud(chunk)) return;
        // The borrower is talking over Ava: stop her and listen from 0.6 s back.
        cutting.current = null;
        muted.current = false;
        cut.stop();
        void post(`calls/${callId.current}/interrupted`).catch(() => {}); // the audio goes either way
        queue(cut.held);
      };

      /** A file starts only once the call exists, so none of it is lost. */
      let take: Awaited<ReturnType<typeof openFile>> | null = null;
      try {
        if (file) {
          take = await openFile(file);
          if (id !== run.current) {
            take.close();
            return null;
          }
          close.current = take.close;
        } else {
          const closeMic = await openMic(hear);
          if (id !== run.current) {
            closeMic();
            return null;
          }
          close.current = closeMic;
        }
      } catch (e) {
        if (id !== run.current) return null;
        setRunning(false);
        setError(file ? (e as Error).message : `No microphone: ${(e as Error).message}`);
        return null;
      }

      // The waveform runs even if the backend is down.
      try {
        const flags = new URLSearchParams();
        for (const [name, on] of Object.entries(options)) if (on) flags.set(name, on === true ? '1' : on);
        const info = await post<CallInfo>(`calls?${flags}`);
        if (id !== run.current) return null;
        callId.current = info.id;
        setEngine(info);
        ready = true;
        take?.play(hear, () => {
          played = true;
          if (ready) void send();
          else void stop(); // the backend went away during the take
        });
        return info;
      } catch (e) {
        if (id !== run.current) return null;
        setError((e as Error).message);
        if (file) void stop();
        return null;
      }
    },
    [stop],
  );

  /** Stops or resumes listening. With `onCut`, speaking over Ava meanwhile resumes it and calls that. */
  const mute = useCallback((on: boolean, onCut?: () => void) => {
    muted.current = on;
    cutting.current =
      on && onCut ? { loud: stopDetector(voice.current.level()), stop: onCut, held: [] } : null;
  }, []);

  return { running, engine, records, error, backlog, wave, start, stop, mute };
}
