import { StateTag } from '@/components/ui/StateTag/StateTag';
import { Tag } from '@/components/ui/Tag/Tag';
import { AI_AGENT_NAME, CURRENT_AGENT } from '@/config';
import { cn } from '@/lib/cn';
import { clock, type TranscriptItem } from '@/lib/desk';
import { firstName } from '@/lib/format';
import type { TranscriptEntry } from '@/types/desk';

const BUBBLES: Record<Exclude<TranscriptEntry['speaker'], 'sys'>, string> = {
  cust: 'rounded-bl-sm border-surface-sunken bg-surface-sunken',
  ai: 'rounded-br-sm border-line bg-surface',
  agent: 'rounded-br-sm border-accent bg-accent',
};

interface TranscriptLineProps {
  item: TranscriptItem;
  callerName: string;
  /** The specialist on the call, for their lines. */
  agent: string | null;
}

export function TranscriptLine({ item, callerName, agent }: TranscriptLineProps) {
  if (item.speaker === 'sys' || item.blocked) {
    return (
      <div className="flex max-w-9/10 items-start gap-2 self-center rounded-md bg-surface-sunken px-2.5 py-1.25 text-xs font-semibold text-muted">
        <span className="font-mono font-normal">{clock(item.at)}</span>
        {item.blocked ? (
          <span>
            <Tag tone="alert">Blocked</Tag> “{item.requests}” was not said:{' '}
            <span className="line-through">{item.text}</span>
          </span>
        ) : (
          item.text
        )}
      </div>
    );
  }

  const fromCaller = item.speaker === 'cust';
  const speaker = fromCaller
    ? firstName(callerName)
    : item.speaker === 'ai'
      ? `${AI_AGENT_NAME} · AI`
      : (agent ?? CURRENT_AGENT.name);

  return (
    <div className={cn('flex flex-col gap-1.25', fromCaller ? 'items-start' : 'items-end')}>
      <div className="flex items-center gap-2 text-xs text-muted">
        <span className="font-bold text-ink">{speaker}</span>
        <span className="font-mono text-2xs">{clock(item.at)}</span>
        {item.state && <StateTag state={item.state} />}
      </div>
      <div
        className={cn(
          'max-w-3/4 rounded-xl border px-3.5 py-2.5 text-sm leading-normal text-pretty',
          BUBBLES[item.speaker],
        )}
      >
        <p>{item.text}</p>
        {item.translation && <p className="mt-1 text-xs text-muted">{item.translation}</p>}
      </div>
    </div>
  );
}
