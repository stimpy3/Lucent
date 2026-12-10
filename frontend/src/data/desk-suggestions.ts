// Lines a specialist can say, chosen by how the borrower sounds. None is written by a model.
import type { Action, State } from '@/types/desk';

export interface DeskSuggestion {
  text: string;
  reason: string;
  /** The action this line carries out. It is offered only while the latch allows that action. */
  action: Action;
  /** Whether the line asks for money or a payment date. Never offered once latched. */
  asksForPayment: boolean;
  states: State[];
}

export const DESK_SUGGESTIONS: DeskSuggestion[] = [
  {
    text: 'I am not going to ask you for any payment today. Tell me what has happened.',
    reason: 'Distress or giving up: listen, no payment ask.',
    action: 'hand off to a human',
    asksForPayment: false,
    states: ['distressed', 'resigned'],
  },
  {
    text: 'There is help for exactly this. I will note your situation and we will talk about options later.',
    reason: 'Reassure without asking for anything.',
    action: 'hand off to a human',
    asksForPayment: false,
    states: ['distressed', 'resigned'],
  },
  {
    text: 'I hear you. Please finish, I am listening.',
    reason: 'Angry: let them finish before anything else.',
    action: 'slow down and empathise',
    asksForPayment: false,
    states: ['angry', 'stressed'],
  },
  {
    text: 'Would a later due date or a smaller instalment make this easier?',
    reason: 'Stressed but still talking: offer restructuring.',
    action: 'offer restructuring',
    asksForPayment: true,
    states: ['stressed', 'angry'],
  },
  {
    text: 'Shall I note Friday as the date you will pay?',
    reason: 'Calm and engaged: confirm a date.',
    action: 'continue',
    asksForPayment: true,
    states: ['calm'],
  },
];
