'use client';

import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { AUDIO_CREDIT } from '@/config';
import { LIVE_API } from '@/lib/sources/live';
import { useDesk } from '@/store/desk-store';

/** 'file' if the backend serves audio, 'mic' if it listens to a microphone. Null until known. */
function useAudioMode(connected: boolean) {
  const [mode, setMode] = useState<'file' | 'mic' | null>(null);

  useEffect(() => {
    if (!connected) return;
    const abort = new AbortController();
    fetch(`${LIVE_API}/audio`, { signal: abort.signal })
      .then((response) => {
        setMode(response.ok ? 'file' : 'mic');
        abort.abort(); // Only the status is wanted; the player loads the sound itself.
      })
      .catch(() => {});
    return () => abort.abort();
  }, [connected]);

  return connected ? mode : null;
}

export function LiveControls({ hidden }: { hidden: boolean }) {
  const connected = useDesk((s) => s.connected);
  const running = useDesk((s) => s.running);
  const engine = useDesk((s) => s.engine);
  const mode = useAudioMode(connected);
  const audio = useRef<HTMLAudioElement>(null);

  const start = () => {
    // Played from the click itself, which browsers require before they allow sound.
    if (audio.current) {
      audio.current.currentTime = 0;
      audio.current.play().catch(() => {});
    }
    fetch(`${LIVE_API}/start`, { method: 'POST' }).catch(() => audio.current?.pause());
  };

  const stop = () => {
    audio.current?.pause();
    fetch(`${LIVE_API}/stop`, { method: 'POST' }).catch(() => {});
  };

  return (
    <div hidden={hidden} className="border-b border-line-soft px-4.5 py-3">
      <div className="flex flex-wrap items-center gap-2.5">
        <Tag tone={connected ? 'accent' : 'alert'}>
          {connected ? (running ? 'Listening' : 'Backend ready') : 'Backend not running'}
        </Tag>
        <Button disabled={!connected || running} onClick={start} className="disabled:opacity-50">
          Start
        </Button>
        <Button variant="outline" disabled={!running} onClick={stop} className="disabled:opacity-50">
          Stop
        </Button>
        {mode && <span className="text-xs text-muted">{mode === 'file' ? 'Audio file' : 'Microphone'}</span>}
        {engine && (
          <span className="ml-auto font-mono text-2xs text-muted">
            {engine.engine} · {engine.device} · m = {engine.m}
          </span>
        )}
      </div>
      {!connected && (
        <p className="mt-2 text-xs text-muted">
          Start it with <code className="font-mono">lucent_demo.py</code> (see docs/README.md). The scripted
          calls work without it.
        </p>
      )}
      {mode === 'file' && (
        <div className="mt-2.5">
          <audio ref={audio} src={`${LIVE_API}/audio`} controls className="h-8 w-full" />
          <p className="mt-1 text-2xs text-muted">{AUDIO_CREDIT || 'Audio source not credited yet.'}</p>
        </div>
      )}
    </div>
  );
}
