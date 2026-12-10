import { create } from 'zustand';
import { CURRENT_AGENT } from '@/config';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { guide, handBack, join, resolve, say } from '@/lib/desk';
import { advanceReplay, createReplayCall, isFinished, type ReplayCall } from '@/lib/sources/replay';
import { useCallCenter } from './call-center-store';

interface DeskState {
  calls: ReplayCall[];
  selectedId: string;

  advance: () => void;
  select: (callId: string) => void;
  /** Join a call yourself, or hand it to a colleague. */
  take: (callId: string, agent?: string) => void;
  handBack: (callId: string) => void;
  resolve: (callId: string) => void;
  guide: (callId: string, text: string) => void;
  say: (callId: string, text: string) => void;
  /** Plays a finished scripted call from the start, as a new call. */
  replayAgain: (callId: string) => void;
}

export const useDesk = create<DeskState>()((set) => {
  const update = (callId: string, change: (call: ReplayCall) => ReplayCall) =>
    set((state) => ({ calls: state.calls.map((c) => (c.id === callId ? change(c) : c)) }));

  return {
    calls: REPLAY_SCRIPTS.map(createReplayCall),
    selectedId: REPLAY_SCRIPTS[0].id,

    advance: () => set((state) => ({ calls: state.calls.map(advanceReplay) })),
    select: (selectedId) => set({ selectedId }),

    take: (callId, agent = CURRENT_AGENT.name) => {
      update(callId, (c) => join(c, agent));
      if (agent === CURRENT_AGENT.name) set({ selectedId: callId });
      else useCallCenter.getState().showToast(`Sent to ${agent}`);
    },

    handBack: (callId) => update(callId, handBack),

    resolve: (callId) => {
      update(callId, resolve);
      useCallCenter.getState().showToast('Call resolved');
    },

    guide: (callId, text) => update(callId, (c) => guide(c, text)),
    say: (callId, text) => update(callId, (c) => say(c, text)),

    replayAgain: (callId) => update(callId, (c) => (isFinished(c) ? createReplayCall(c.script) : c)),
  };
});

export const useSelectedDeskCall = () =>
  useDesk((s) => s.calls.find((c) => c.id === s.selectedId) ?? s.calls[0]);
