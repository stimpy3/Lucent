import { create } from 'zustand';
import { INITIAL_PROMISES } from '@/data/promises';
import { LIVE_API } from '@/lib/sources/live';
import type { PaymentPromise, PromiseStatus } from '@/types/promise';

interface AppState {
  promises: PaymentPromise[];
  /** The call a promise is being recorded on, if the form is open. */
  promiseCallId: string | null;
  lastViewedBorrowerId: string;
  toast: string | null;

  openPromiseForm: (callId: string) => void;
  closePromiseForm: () => void;
  addPromise: (promise: Omit<PaymentPromise, 'id'>) => string;
  /** Takes in the promises the backend has kept. Without a backend the seed list stays. */
  loadPromises: () => Promise<void>;
  closePromise: (id: string, status: Extract<PromiseStatus, 'kept' | 'broken'>) => void;
  viewBorrower: (borrowerId: string) => void;
  showToast: (message: string) => void;
  clearToast: () => void;
}

/** Keeps a promise on the backend. If it is not running, the promise stays in this tab only. */
const save = (promise: PaymentPromise) =>
  fetch(`${LIVE_API}/promises`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(promise),
  }).catch(() => {});

export const useApp = create<AppState>()((set, get) => ({
  promises: INITIAL_PROMISES,
  promiseCallId: null,
  lastViewedBorrowerId: 'sharma',
  toast: null,

  openPromiseForm: (promiseCallId) => set({ promiseCallId }),
  closePromiseForm: () => set({ promiseCallId: null }),

  addPromise: (promise) => {
    const id = `PTP-${101 + get().promises.length}`;
    set((state) => ({ promiseCallId: null, promises: [{ ...promise, id }, ...state.promises] }));
    void save({ ...promise, id });
    return id;
  },

  closePromise: (id, status) => {
    set((state) => ({ promises: state.promises.map((p) => (p.id === id ? { ...p, status } : p)) }));
    get().showToast(`${id} marked ${status}`);
    const changed = get().promises.find((p) => p.id === id);
    if (changed) void save(changed);
  },

  loadPromises: async () => {
    try {
      const response = await fetch(`${LIVE_API}/promises`);
      if (!response.ok) return;
      const kept = (await response.json()) as PaymentPromise[];
      const ids = new Set(kept.map((p) => p.id));
      set((state) => ({ promises: [...kept.reverse(), ...state.promises.filter((p) => !ids.has(p.id))] }));
    } catch {
      // No backend: the seed list is all there is.
    }
  },

  viewBorrower: (lastViewedBorrowerId) => set({ lastViewedBorrowerId }),
  showToast: (toast) => set({ toast }),
  clearToast: () => set({ toast: null }),
}));
