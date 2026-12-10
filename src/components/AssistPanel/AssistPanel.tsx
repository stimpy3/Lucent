'use client';

import { Icon } from '@/components/ui/Icon/Icon';
import { CUSTOMERS } from '@/data/customers';
import { SUGGESTIONS } from '@/data/suggestions';
import { firstName } from '@/lib/format';
import type { Call } from '@/types';
import { SuggestionCard } from './SuggestionCard';
import { WrapUpBar } from './WrapUpBar';

/** Suggested lines and wrap-up actions, shown once you've joined a call. */
export function AssistPanel({ call }: { call: Call }) {
  const suggestions = SUGGESTIONS[call.customerId] ?? SUGGESTIONS.fallback;
  const name = firstName(CUSTOMERS[call.customerId].name);

  return (
    <div className="flex max-h-83 min-h-0 flex-none flex-col border-t border-line-soft bg-surface-soft">
      <div className="flex items-center gap-2.5 px-4 pt-3 pb-2">
        <span className="grid size-6.5 place-items-center rounded-full bg-accent">
          <Icon name="spark" size={14} />
        </span>
        <h2 className="text-sm font-bold">Suggested lines</h2>
        <span className="flex-1 text-xs text-muted">
          From the transcript, live readings and {name}&apos;s accounts
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 overflow-auto px-4 pt-0.5 pb-3">
        {suggestions.map((suggestion, index) => (
          <SuggestionCard key={suggestion.text} call={call} suggestion={suggestion} index={index} />
        ))}
      </div>

      <WrapUpBar callId={call.id} />
    </div>
  );
}
