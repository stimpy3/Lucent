'use client';

import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { post } from '@/lib/api';
import { cn } from '@/lib/cn';
import { concat, openMic, SAMPLE_RATE } from '@/lib/dev/mic';
import { hush, speak } from '@/lib/speak';

interface Line {
  role: 'user' | 'assistant';
  content: string;
}

type Phase = 'idle' | 'listening' | 'thinking' | 'speaking';

const BUTTON: Record<Phase, string> = {
  idle: 'Tap to speak',
  listening: 'Send',
  thinking: 'Thinking…',
  speaking: 'Stop Ava',
};

/** The backend takes at most 30 s at a time. */
const MAX_SAMPLES = SAMPLE_RATE * 30;

function base64(audio: Float32Array) {
  const bytes = new Uint8Array(audio.buffer, audio.byteOffset, audio.byteLength);
  let text = '';
  for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(text);
}

/** A plain conversation with the agent, to check that hearing, replying and speaking work. */
export function TalkPage() {
  const [phase, setPhase] = useState<Phase>('idle');
  const [lines, setLines] = useState<Line[]>([]);
  const [error, setError] = useState<string | null>(null);
  const chunks = useRef<Float32Array[]>([]);
  const closeMic = useRef<(() => void) | null>(null);

  useEffect(
    () => () => {
      closeMic.current?.();
      hush();
    },
    [],
  );

  const listen = async () => {
    setError(null);
    chunks.current = [];
    try {
      closeMic.current = await openMic((chunk) => chunks.current.push(chunk));
      setPhase('listening');
    } catch (e) {
      setError(`No microphone: ${(e as Error).message}`);
    }
  };

  const send = async () => {
    closeMic.current?.();
    closeMic.current = null;
    const audio = concat(chunks.current).slice(-MAX_SAMPLES);
    if (!audio.length) return setPhase('idle');
    setPhase('thinking');
    try {
      const { text, reply } = await post<{ text: string; reply: string }>('talk', {
        audio: base64(audio),
        history: lines,
      });
      if (text) setLines([...lines, { role: 'user', content: text }, { role: 'assistant', content: reply }]);
      setPhase('speaking');
      await speak(reply);
    } catch (e) {
      setError((e as Error).message);
    }
    setPhase('idle');
  };

  const press = { idle: listen, listening: send, thinking: undefined, speaking: hush }[phase];

  return (
    <div className="mx-auto flex h-full max-w-2xl flex-col gap-3">
      <header>
        <h1 className="text-lg font-extrabold">Talk to Ava</h1>
        <p className="text-xs text-muted">
          A plain conversation in English. No emotion detection, and nothing is saved.
        </p>
      </header>

      <ul
        className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto rounded-card border border-line bg-surface p-3"
        aria-live="polite"
      >
        {lines.length === 0 && <li className="text-xs text-muted">Nothing said yet.</li>}
        {lines.map(({ role, content }, i) => (
          <li
            key={i}
            className={cn(
              'max-w-[85%] rounded-card p-2.5 text-sm',
              role === 'user' ? 'self-end bg-accent-soft' : 'self-start bg-surface-sunken',
            )}
          >
            <span className="block text-2xs font-bold text-muted">
              {role === 'user' ? 'You (as heard)' : 'Ava'}
            </span>
            {content}
          </li>
        ))}
      </ul>

      {error && (
        <p role="alert" className="rounded-card bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink">
          {error}
        </p>
      )}

      <div className="flex gap-2">
        <Button onClick={press} disabled={phase === 'thinking'} className="flex-1 disabled:opacity-40">
          {BUTTON[phase]}
        </Button>
        <Button variant="outline" disabled={phase !== 'idle'} onClick={() => setLines([])}>
          Start over
        </Button>
      </div>
    </div>
  );
}
