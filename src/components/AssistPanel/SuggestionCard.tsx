'use client';

import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { cn } from '@/lib/cn';
import { useCallCenter } from '@/store/call-center-store';
import type { Call, Suggestion } from '@/types';

interface SuggestionCardProps {
  call: Call;
  suggestion: Suggestion;
  index: number;
}

export function SuggestionCard({ call, suggestion, index }: SuggestionCardProps) {
  const saySuggestion = useCallCenter((s) => s.saySuggestion);
  const runSuggestionAction = useCallCenter((s) => s.runSuggestionAction);

  const said = call.usedSuggestions.includes(index);
  const showAction = suggestion.action && !call.completedActions.includes(index);

  return (
    <article
      className={cn('flex flex-col gap-2 rounded-lg border border-line bg-surface p-3', said && 'opacity-50')}
    >
      <p className="text-sm leading-normal font-semibold text-pretty">“{suggestion.text}”</p>
      <p className="text-xs leading-snug text-muted">{suggestion.reason}</p>
      <div className="mt-auto flex flex-wrap items-center gap-1.5">
        {suggestion.sources.map((source) => (
          <Tag key={source} tone="accent">
            {source}
          </Tag>
        ))}
        <span className="flex-1" />
        {showAction && (
          <Button variant="secondary" size="sm" onClick={() => runSuggestionAction(call.id, index)}>
            {suggestion.action}
          </Button>
        )}
        {said ? (
          <Tag>Said</Tag>
        ) : (
          <Button size="sm" onClick={() => saySuggestion(call.id, index)}>
            Say this
          </Button>
        )}
      </div>
    </article>
  );
}
