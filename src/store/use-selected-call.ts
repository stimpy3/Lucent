import { useCallCenter } from './call-center-store';

export function useSelectedCall() {
  return useCallCenter((s) => s.calls.find((c) => c.id === s.selectedCallId) ?? s.calls[0]);
}
