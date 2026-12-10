import { create } from 'zustand';
import { CURRENT_AGENT } from '@/config';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { SUGGESTIONS } from '@/data/suggestions';
import { INITIAL_TICKETS } from '@/data/tickets';
import { dominantEmotionLabel } from '@/lib/emotions';
import { line } from '@/lib/script';
import { advanceReplay, createReplayCall, type ReplayCall } from '@/lib/sources/replay';
import { advanceCalls, createInitialCalls } from '@/lib/simulation';
import type { Call, CustomerId, ScriptLine, Ticket } from '@/types';

const REPLY_DELAY_MS = 1800;

interface CallCenterState {
  calls: Call[];
  /** Calls in the new shape. Screens move over to these one at a time (tasks/plan.md). */
  deskCalls: ReplayCall[];
  tickets: Ticket[];
  tick: number;
  selectedCallId: string;
  lastViewedCustomerId: CustomerId;
  handoffCallId: string | null;
  handoffStartedTick: number;
  followUpCallId: string | null;
  toast: string | null;

  advance: () => void;
  advanceDesk: () => void;
  selectCall: (callId: string) => void;
  viewCustomer: (customerId: CustomerId) => void;
  takeCall: (callId: string, agent?: string) => void;
  dismissHandoff: () => void;
  handBackToAi: (callId: string) => void;
  resolveCall: (callId: string) => void;
  sendGuidance: (callId: string, text: string) => void;
  saySuggestion: (callId: string, index: number) => void;
  runSuggestionAction: (callId: string, index: number) => void;
  openFollowUp: (callId: string) => void;
  closeFollowUp: () => void;
  createFollowUp: (callId: string, promise: string, dueLabel: string) => void;
  resolveTicket: (ticketId: string) => void;
  showToast: (message: string) => void;
  clearToast: () => void;
}

/** Drops unspoken script lines and appends one that is spoken now. */
function appendLine(call: Call, newLine: ScriptLine): Call {
  const script = [...call.script.slice(0, call.shownLines), newLine];
  return { ...call, script, shownLines: script.length };
}

export const useCallCenter = create<CallCenterState>()((set, get) => {
  const updateCall = (callId: string, update: (call: Call) => Call) =>
    set((state) => ({ calls: state.calls.map((c) => (c.id === callId ? update(c) : c)) }));

  const pushLine = (callId: string, newLine: ScriptLine) =>
    updateCall(callId, (call) => appendLine(call, newLine));

  const endCall = (callId: string, note: string) =>
    updateCall(callId, (call) => ({ ...appendLine(call, line('sys', note)), status: 'ended' }));

  const findCall = (callId: string) => get().calls.find((c) => c.id === callId);

  const suggestionFor = (call: Call, index: number) =>
    (SUGGESTIONS[call.customerId] ?? SUGGESTIONS.fallback)[index];

  return {
    calls: createInitialCalls(),
    deskCalls: REPLAY_SCRIPTS.map(createReplayCall),
    tickets: INITIAL_TICKETS,
    tick: 0,
    selectedCallId: 'C-4821',
    lastViewedCustomerId: 'okafor',
    handoffCallId: null,
    handoffStartedTick: 0,
    followUpCallId: null,
    toast: null,

    advance: () =>
      set((state) => {
        const { calls, handoffCallId } = advanceCalls(state.calls, state.tick, state.handoffCallId);
        const isNewHandoff = handoffCallId !== state.handoffCallId;
        return {
          calls,
          handoffCallId,
          handoffStartedTick: isNewHandoff ? state.tick : state.handoffStartedTick,
          tick: state.tick + 1,
        };
      }),

    advanceDesk: () => set((state) => ({ deskCalls: state.deskCalls.map(advanceReplay) })),

    selectCall: (selectedCallId) => set({ selectedCallId }),
    viewCustomer: (lastViewedCustomerId) => set({ lastViewedCustomerId }),

    takeCall: (callId, agent = CURRENT_AGENT.name) => {
      updateCall(callId, (call) => {
        // Joining reveals the rest of the script before the join note.
        const script = [...call.script, line('sys', `${agent} joined · Ava moved to assist mode`)];
        return { ...call, status: 'human', agent, script, shownLines: script.length };
      });

      if (agent === CURRENT_AGENT.name) {
        set({ handoffCallId: null, selectedCallId: callId });
      } else {
        set({ handoffCallId: null });
        get().showToast(`Sent to ${agent}`);
      }
    },

    dismissHandoff: () => {
      const callId = get().handoffCallId;
      if (callId) updateCall(callId, (c) => ({ ...c, status: 'ai', dismissed: true }));
      set({ handoffCallId: null });
    },

    handBackToAi: (callId) => {
      pushLine(callId, line('sys', `${CURRENT_AGENT.name} left · Ava resumed`));
      updateCall(callId, (c) => ({ ...c, status: 'ai', dismissed: true, agent: null }));
    },

    resolveCall: (callId) => {
      endCall(callId, `Call ended · resolved by ${CURRENT_AGENT.name}`);
      get().showToast('Call resolved');
    },

    sendGuidance: (callId, text) => pushLine(callId, line('sys', `Guidance to Ava: “${text}”`)),

    saySuggestion: (callId, index) => {
      const call = findCall(callId);
      if (!call) return;
      const suggestion = suggestionFor(call, index);

      updateCall(callId, (c) => ({ ...c, usedSuggestions: [...c.usedSuggestions, index] }));
      pushLine(callId, line('agent', suggestion.text, null, { by: CURRENT_AGENT.name }));
      setTimeout(() => pushLine(callId, suggestion.reply), REPLY_DELAY_MS);
    },

    runSuggestionAction: (callId, index) => {
      const call = findCall(callId);
      const note = call && suggestionFor(call, index).actionNote;
      if (!note) return;

      pushLine(callId, line('sys', note));
      updateCall(callId, (c) => ({ ...c, completedActions: [...c.completedActions, index] }));
      get().showToast(note);
    },

    openFollowUp: (followUpCallId) => set({ followUpCallId }),
    closeFollowUp: () => set({ followUpCallId: null }),

    createFollowUp: (callId, promise, dueLabel) => {
      const call = findCall(callId);
      if (!call) return;
      const id = `OT-${3321 + get().tickets.length}`;
      const ticket: Ticket = {
        id,
        customerId: call.customerId,
        subject: call.topic,
        promise,
        by: CURRENT_AGENT.name,
        byAi: false,
        created: '10 Dec',
        due: dueLabel.replace(/^\w+ /, ''), // "Mon 14 Dec" → "14 Dec"
        group: 'upcoming',
        owner: CURRENT_AGENT.name,
        emotionAtClose: `${dominantEmotionLabel(call.readings)} at close`,
        context: [[CURRENT_AGENT.firstName, promise]],
      };

      endCall(callId, `Call ended · follow-up ${id} created`);
      set((state) => ({ followUpCallId: null, tickets: [ticket, ...state.tickets] }));
      get().showToast(`${id} added to open tickets`);
    },

    resolveTicket: (ticketId) => {
      set((state) => ({ tickets: state.tickets.filter((t) => t.id !== ticketId) }));
      get().showToast(`${ticketId} resolved`);
    },

    showToast: (toast) => set({ toast }),
    clearToast: () => set({ toast: null }),
  };
});
