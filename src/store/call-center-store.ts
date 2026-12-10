import { create } from 'zustand';
import { CURRENT_AGENT } from '@/config';
import { INITIAL_TICKETS } from '@/data/tickets';
import { dominantEmotionLabel } from '@/lib/emotions';
import { line } from '@/lib/script';
import { advanceCalls, createInitialCalls } from '@/lib/simulation';
import type { Call, CustomerId, ScriptLine, Ticket } from '@/types';

interface CallCenterState {
  calls: Call[];
  tickets: Ticket[];
  tick: number;
  selectedCallId: string;
  lastViewedCustomerId: CustomerId;
  handoffCallId: string | null;
  handoffStartedTick: number;
  followUpCallId: string | null;
  toast: string | null;

  advance: () => void;
  selectCall: (callId: string) => void;
  viewCustomer: (customerId: CustomerId) => void;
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

  const endCall = (callId: string, note: string) =>
    updateCall(callId, (call) => ({ ...appendLine(call, line('sys', note)), status: 'ended' }));

  const findCall = (callId: string) => get().calls.find((c) => c.id === callId);

  return {
    calls: createInitialCalls(),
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

    selectCall: (selectedCallId) => set({ selectedCallId }),
    viewCustomer: (lastViewedCustomerId) => set({ lastViewedCustomerId }),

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
