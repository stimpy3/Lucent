'use client';

import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import type { DeskSuggestion } from '@/data/desk-suggestions';
import { cn } from '@/lib/cn';
import { useDesk } from '@/store/desk-store';
import type { DeskCall } from '@/types/desk';

export function SuggestionCard({ call, suggestion }: { call: DeskCall; suggestion: DeskSuggestion }) {
  const say = useDesk((s) => s.say);
  const said = call.notes.some((note) => note.text === suggestion.text);

  return (
    <article
      className={cn('flex flex-col gap-2 rounded-lg border border-line bg-surface p-3', said && 'opacity-50')}
    >
      <p className="text-sm leading-normal font-semibold text-pretty">“{suggestion.text}”</p>
      <p className="text-xs leading-snug text-muted">{suggestion.reason}</p>
      <div className="mt-auto flex items-center justify-end">
        {said ? (
          <Tag>Said</Tag>
        ) : (
          <Button size="sm" onClick={() => say(call.id, suggestion.text)}>
            Say this
          </Button>
        )}
      </div>
    </article>
  );
}
