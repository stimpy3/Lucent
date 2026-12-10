import { Icon } from '@/components/ui/Icon/Icon';
import { suggestionsFor } from '@/lib/suggestions';
import type { DeskCall } from '@/types/desk';
import { SuggestionCard } from './SuggestionCard';
import { ToneDemo } from './ToneDemo';
import { WrapUpBar } from './WrapUpBar';

/** Suggested lines and wrap-up actions, shown once you've joined a call. */
export function AssistPanel({ call }: { call: DeskCall }) {
  return (
    <div className="flex max-h-83 min-h-0 flex-none flex-col border-t border-line-soft bg-surface-soft">
      <div className="flex items-center gap-2.5 px-4 pt-3 pb-2">
        <span className="grid size-6.5 place-items-center rounded-full bg-accent">
          <Icon name="spark" size={14} />
        </span>
        <h2 className="text-sm font-bold">Suggested lines</h2>
        <span className="flex-1 text-xs text-muted">
          {call.latched ? 'No payment ask on this call' : 'Chosen by how the borrower sounds'}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 overflow-auto px-4 pt-0.5 pb-3">
        {suggestionsFor(call).map((suggestion) => (
          <SuggestionCard key={suggestion.text} call={call} suggestion={suggestion} />
        ))}
      </div>

      {call.source === 'replay' && <ToneDemo call={call} />}

      <WrapUpBar call={call} />
    </div>
  );
}
