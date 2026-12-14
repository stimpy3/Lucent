// State and action strings are exactly the backend's, so nothing is translated between them.

export type State = 'calm' | 'angry' | 'distressed' | 'stressed' | 'resigned';

export const ACTIONS = [
  'continue',
  'slow down and empathise',
  'offer restructuring',
  'hand off to a human',
  'push for payment today',
  'warn about consequences',
] as const;
