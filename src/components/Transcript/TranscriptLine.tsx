import { Tag } from '@/components/ui/Tag/Tag';
import { AI_AGENT_NAME, CURRENT_AGENT, SETTINGS } from '@/config';
import { cn } from '@/lib/cn';
import { escalationIndex, peakEmotionLabel } from '@/lib/emotions';
import { firstName, formatDuration } from '@/lib/format';
import type { ScriptLine, Speaker } from '@/types';

const BUBBLES: Record<Exclude<Speaker, 'sys'>, string> = {
  cust: 'rounded-bl-sm border-surface-sunken bg-surface-sunken',
  ai: 'rounded-br-sm border-line bg-surface',
  agent: 'rounded-br-sm border-accent bg-accent',
};

interface TranscriptLineProps {
  line: ScriptLine;
  index: number;
  customerName: string;
}

export function TranscriptLine({ line, index, customerName }: TranscriptLineProps) {
  // The demo script has no timestamps, so space lines evenly.
  const time = formatDuration(4 + index * 19);

  if (line.speaker === 'sys') {
    return (
      <div className="flex items-center gap-2 self-center rounded-md bg-surface-sunken px-2.5 py-1.25 text-xs font-semibold text-muted">
        <span className="font-mono font-normal">{time}</span>
        {line.text}
      </div>
    );
  }

  const fromCustomer = line.speaker === 'cust';
  const speaker = fromCustomer
    ? firstName(customerName)
    : line.speaker === 'ai'
      ? `${AI_AGENT_NAME} · AI`
      : (line.by ?? CURRENT_AGENT.name);

  return (
    <div className={cn('flex flex-col gap-1.25', fromCustomer ? 'items-start' : 'items-end')}>
      <div className="flex items-center gap-2 text-xs text-muted">
        <span className="font-bold text-ink">{speaker}</span>
        <span className="font-mono text-2xs">{time}</span>
        {line.readings && (
          <Tag tone={escalationIndex(line.readings) >= SETTINGS.handoffThreshold ? 'alert' : 'neutral'}>
            {peakEmotionLabel(line.readings)}
          </Tag>
        )}
      </div>
      <p
        className={cn(
          'max-w-3/4 rounded-xl border px-3.5 py-2.5 text-sm leading-normal text-pretty',
          BUBBLES[line.speaker],
        )}
      >
        {line.text}
      </p>
    </div>
  );
}
