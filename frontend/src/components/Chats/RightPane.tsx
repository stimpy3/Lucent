import type { ReactNode } from 'react';
import { Card } from '@/components/ui/Card/Card';
import { Facts } from '@/components/ui/Facts/Facts';
import { ScoreBars, type Scores } from '@/components/ui/ScoreBars/ScoreBars';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { State } from '@/types/desk';
import { ActionGrid } from './ActionGrid';

/** Chat beside pane: the pane takes its full width once the window has room for it. */
export const WITH_PANE =
  'grid min-h-0 grid-cols-[minmax(0,1fr)_17rem] grid-rows-[minmax(0,1fr)] gap-3 min-[1200px]:grid-cols-[minmax(0,1fr)_23.75rem]';

/** What is known about the voice, from a live call or written for a sample. Anything missing shows as a dash. */
export interface Voice {
  state?: State;
  scores?: Scores;
  energy?: number | null;
  mood?: number | null;
  action?: string | null;
  /** What the latch allows now. Without it, only the action's name is shown. */
  allowed?: string[];
  /** The call was marked as a vulnerable borrower. */
  vulnerable?: boolean;
  tone?: string;
  speed?: number;
  why?: string;
}

const NO_SCORES: Scores = { calm: null, stressed: null, angry: null, distressed: null, resigned: null };

const signed = (v?: number | null) => (v == null ? undefined : `${v >= 0 ? '+' : ''}${v.toFixed(2)}`);

/** The column of cards beside a conversation. `children` go on top, `below` at the end. */
export function RightPane({
  voice,
  sample,
  children,
  below,
}: {
  voice: Voice;
  sample?: boolean;
  children?: ReactNode;
  below?: ReactNode;
}) {
  return (
    <aside aria-label="About this call" className="flex min-h-0 flex-col gap-3 overflow-y-auto">
      {children}
      <Card icon="user" title="Borrower sounds" subtitle="From the voice only, never the words">
        {voice.state && (
          <div>
            <StateTag state={voice.state} />
          </div>
        )}
        {sample ? (
          <p className="text-2xs text-muted">A written sample, so there are no scores.</p>
        ) : (
          <>
            <ScoreBars scores={voice.scores ?? NO_SCORES} active={voice.state} />
            <Facts
              facts={[
                ['Energy', signed(voice.energy)],
                ['Mood', signed(voice.mood)],
              ]}
            />
            <p className="text-2xs text-muted">Stressed and resigned need 15 seconds of speech first.</p>
          </>
        )}
      </Card>
      <Card icon="spark" title="Action and tone" subtitle="Chosen by the decision matrix">
        {voice.vulnerable && <p className="text-xs font-bold text-warn">Vulnerable borrower: no pressure.</p>}
        {voice.allowed && (
          <ActionGrid allowed={voice.allowed} current={voice.action} vulnerable={voice.vulnerable} />
        )}
        <Facts
          facts={[
            ...(voice.allowed ? [] : [['Action', voice.action] as [string, string | null | undefined]]),
            ['Tone', voice.tone],
            ['Speed', voice.speed?.toFixed(2)],
            ['Why', voice.why],
          ]}
        />
      </Card>
      {below}
    </aside>
  );
}
