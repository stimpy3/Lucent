import type { TagTone } from '@/components/ui/Tag/Tag';
import { AI_AGENT_NAME, CURRENT_AGENT } from '@/config';
import type { Call } from '@/types';

export const isLive = (call: Call) => call.status !== 'ended';
export const isHandledByAi = (call: Call) => call.status === 'ai' || call.status === 'pending';
export const isMine = (call: Call) => call.status === 'human' && call.agent === CURRENT_AGENT.name;

export function callStatus(call: Call): { label: string; tone: TagTone } {
  switch (call.status) {
    case 'ai':
      return { label: `${AI_AGENT_NAME} · AI`, tone: 'neutral' };
    case 'pending':
      return { label: 'Needs a person', tone: 'alert' };
    case 'human':
      return { label: call.agent ?? 'Specialist', tone: 'accent' };
    case 'ended':
      return { label: 'Ended', tone: 'neutral' };
  }
}
