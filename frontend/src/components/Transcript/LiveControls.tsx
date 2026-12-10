'use client';

import { useEffect, useRef, useState } from 'react';
import { Button, buttonClasses } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { AUDIO_CREDIT } from '@/config';
import { LIVE_API } from '@/lib/sources/live';
import { useDesk } from '@/store/desk-store';

/** A button that picks an audio file and sends it to the backend. */
function SendFile({
  label,
  path,
  disabled,
  onReply,
}: {
  label: string;
  path: string;
  disabled: boolean;
  onReply: (reply: Record<string, unknown>) => void;
}) {
  const send = async (file: File) => {
    try {
      const response = await fetch(`${LIVE_API}/${path}?name=${encodeURIComponent(file.name)}`, {
        method: 'POST',
        body: file,
      });
      onReply((await response.json()) as Record<string, unknown>);
    } catch {
      onReply({ error: 'The backend did not answer.' });
    }
  };

  return (
    <label
      className={buttonClasses({
        variant: 'outline',
        size: 'sm',
        className: disabled ? 'pointer-events-none opacity-50' : 'cursor-pointer',
      })}
    >
      {label}
      <input
        type="file"
        accept="audio/*"
        className="sr-only"
        disabled={disabled}
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = '';
          if (file) void send(file);
        }}
      />
    </label>
  );
}

/** 'file' if the backend serves audio, 'mic' if it listens to a microphone. Null until known. */
function useAudioMode(connected: boolean, uploads: number) {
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
  }, [connected, uploads]);

  return connected ? mode : null;
}

export function LiveControls({ hidden }: { hidden: boolean }) {
  const connected = useDesk((s) => s.connected);
  const running = useDesk((s) => s.running);
  const engine = useDesk((s) => s.engine);
  /** Counts files sent, so the player loads the new one. */
  const [uploads, setUploads] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [tone, setTone] = useState<string | null>(null);
  const mode = useAudioMode(connected, uploads);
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
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <SendFile
          label="Use an audio file"
          path="audio"
          disabled={!connected || running}
          onReply={(reply) => {
            setUploadError((reply.error as string | undefined) ?? null);
            if (!reply.error) setUploads((n) => n + 1);
          }}
        />
        <SendFile
          label="Check a collector recording"
          path="collector/tone"
          disabled={!connected || running}
          onReply={(reply) => {
            setUploadError((reply.error as string | undefined) ?? null);
            setTone((reply.tone as string | undefined) ?? null);
          }}
        />
        {tone && (
          <Tag tone={tone === 'pressuring' ? 'alert' : 'neutral'}>Collector sounds {tone}</Tag>
        )}
      </div>
      {uploadError && <p className="mt-1 text-xs font-bold text-alert-ink">{uploadError}</p>}
      {!connected && (
        <p className="mt-2 text-xs text-muted">
          Start it with <code className="font-mono">python -m api</code> (see docs/README.md). The scripted
          calls work without it.
        </p>
      )}
      {mode === 'file' && (
        <div className="mt-2.5">
          <audio ref={audio} src={`${LIVE_API}/audio?v=${uploads}`} controls className="h-8 w-full" />
          <p className="mt-1 text-2xs text-muted">{AUDIO_CREDIT || 'Audio source not credited yet.'}</p>
        </div>
      )}
    </div>
  );
}
