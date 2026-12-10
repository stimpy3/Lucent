import { create } from 'zustand';
import { CURRENT_AGENT } from '@/config';
import { REPLAY_SCRIPTS } from '@/data/replay-calls';
import { guide, handBack, isReplay, join, resolve, say } from '@/lib/desk';
import * as live from '@/lib/sources/live';
import { advanceReplay, createReplayCall, isFinished } from '@/lib/sources/replay';
import type { CollectorTone, DeskCall } from '@/types/desk';
import { useApp } from './app-store';

interface DeskState {
  calls: DeskCall[];
  selectedId: string;
  /** Whether the backend's event stream is open. */
  connected: boolean;
  /** The scripted calls are running. They wait for a button, so no alert interrupts a demo. */
  playing: boolean;
  setPlaying: (playing: boolean) => void;
  /** A live run is in progress. */
  running: boolean;
  engine: live.Engine | null;
  /** Borrowers whose call locked and was then replayed: they stay marked vulnerable. */
  flagged: string[];

  advance: () => void;
  connect: () => void;
  receive: (message: live.ServerMessage) => void;
  disconnect: () => void;
  select: (callId: string) => void;
  /** Join a call yourself, or hand it to a colleague. */
  take: (callId: string, agent?: string) => void;
  handBack: (callId: string) => void;
  resolve: (callId: string) => void;
  guide: (callId: string, text: string) => void;
  say: (callId: string, text: string, tone?: CollectorTone) => void;
  /** Plays a finished scripted call from the start, as a new call. */
  replayAgain: (callId: string) => void;
}

/** The newest live call is the one the backend is talking about. New ones go to the front. */
const newestLive = (calls: DeskCall[]) => calls.find((c) => c.source === 'live')!;

/** Puts the live line back into the list, adding it if a new call began. */
function withLive(calls: DeskCall[], call: DeskCall) {
  return calls.some((c) => c.id === call.id)
    ? calls.map((c) => (c.id === call.id ? call : c))
    : [call, ...calls];
}

export const useDesk = create<DeskState>()((set) => {
  const update = (callId: string, change: (call: DeskCall) => DeskCall) =>
    set((state) => ({ calls: state.calls.map((c) => (c.id === callId ? change(c) : c)) }));

  return {
    calls: [...REPLAY_SCRIPTS.map((script) => createReplayCall(script)), live.createLiveCall(1)],
    selectedId: REPLAY_SCRIPTS[0].id,
    playing: false,
    setPlaying: (playing) => set({ playing }),
    connected: false,
    running: false,
    engine: null,
    flagged: [],

    advance: () =>
      set((state) => {
        if (!state.playing) return state;
        const calls = state.calls.map((c) => (isReplay(c) ? advanceReplay(c) : c));
        // Once every script is over there is nothing new to draw.
        return calls.some((c, i) => c !== state.calls[i]) ? { calls } : state;
      }),

    connect: () => set({ connected: true }),

    receive: (message) =>
      set((state) => {
        const line = live.receive({ call: newestLive(state.calls), running: state.running }, message);
        return {
          calls: withLive(state.calls, line.call),
          running: line.running,
          engine: message.type === 'start' ? message : state.engine,
          selectedId: message.type === 'start' ? line.call.id : state.selectedId,
        };
      }),

    disconnect: () =>
      set((state) => {
        const line = live.disconnect({ call: newestLive(state.calls), running: state.running });
        return { connected: false, running: false, calls: withLive(state.calls, line.call) };
      }),

    select: (selectedId) => set({ selectedId }),

    take: (callId, agent = CURRENT_AGENT.name) => {
      update(callId, (c) => join(c, agent));
      if (agent === CURRENT_AGENT.name) set({ selectedId: callId });
      else useApp.getState().showToast(`Sent to ${agent}`);
    },

    handBack: (callId) => update(callId, handBack),

    resolve: (callId) => {
      update(callId, resolve);
      useApp.getState().showToast('Call resolved');
    },

    guide: (callId, text) => update(callId, (c) => guide(c, text)),
    say: (callId, text, tone) => update(callId, (c) => say(c, text, tone)),

    replayAgain: (callId) =>
      set((state) => {
        const call = state.calls.find((c) => c.id === callId);
        if (!call || !isReplay(call) || !isFinished(call)) return state;
        return {
          calls: state.calls.map((c) =>
            c === call ? createReplayCall(call.script, call.noPressure || call.latched) : c,
          ),
          flagged: call.latched && call.borrowerId ? [...state.flagged, call.borrowerId] : state.flagged,
        };
      }),
  };
});

export const useSelectedDeskCall = () =>
  useDesk((s) => s.calls.find((c) => c.id === s.selectedId) ?? s.calls[0]);
