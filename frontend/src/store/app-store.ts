import { create } from 'zustand';
import { INITIAL_PROMISES } from '@/data/promises';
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
  closePromise: (id: string, status: Extract<PromiseStatus, 'kept' | 'broken'>) => void;
  viewBorrower: (borrowerId: string) => void;
  showToast: (message: string) => void;
  clearToast: () => void;
}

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
    return id;
  },

  closePromise: (id, status) => {
    set((state) => ({ promises: state.promises.map((p) => (p.id === id ? { ...p, status } : p)) }));
    get().showToast(`${id} marked ${status}`);
  },

  viewBorrower: (lastViewedBorrowerId) => set({ lastViewedBorrowerId }),
  showToast: (toast) => set({ toast }),
  clearToast: () => set({ toast: null }),
}));
