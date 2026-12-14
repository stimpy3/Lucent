import { actingState } from '@/lib/apply-record';
import { DESK_SUGGESTIONS, type DeskSuggestion } from '@/data/desk-suggestions';
import type { DeskCall } from '@/types/desk';

/** Lines to offer now. A latched call gets nothing that asks for money. */
export function suggestionsFor(call: DeskCall): DeskSuggestion[] {
  if (call.latched) {
    return DESK_SUGGESTIONS.filter((s) => !s.asksForPayment && s.action === 'hand off to a human');
  }
  const state = actingState(call) ?? 'calm';
  return DESK_SUGGESTIONS.filter((s) => s.states.includes(state) && call.allowed.includes(s.action));
}
