'use client';

import { type SubmitEvent, useState } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import { useCallCenter } from '@/store/call-center-store';

/** Private guidance to the AI that the customer doesn't hear. */
export function WhisperBar({ callId }: { callId: string }) {
  const [text, setText] = useState('');
  const sendGuidance = useCallCenter((s) => s.sendGuidance);

  const handleSubmit = (event: SubmitEvent) => {
    event.preventDefault();
    if (!text.trim()) return;
    sendGuidance(callId, text.trim());
    setText('');
  };

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-2 border-t border-line-soft px-3.5 py-3">
      <span className="grid size-7.5 flex-none place-items-center rounded-full bg-accent-soft">
        <Icon name="spark" size={15} />
      </span>
      <input
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder="Whisper guidance to Ava. The customer won't hear it."
        className="h-9.5 flex-1 rounded-lg border border-line bg-surface-soft px-3 text-body font-medium"
      />
      <button type="submit" className="grid size-9.5 place-items-center rounded-full bg-ink text-surface">
        <Icon name="send" size={15} />
      </button>
    </form>
  );
}
