import type { ReactNode } from 'react';
import { Card } from '@/components/ui/Card/Card';
import { ScoreBars, type Scores } from '@/components/ui/ScoreBars/ScoreBars';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { State } from '@/types/desk';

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
  tone?: string;
  speed?: number;
  why?: string;
}

const NO_SCORES: Scores = { calm: null, stressed: null, angry: null, distressed: null, resigned: null };

const signed = (v?: number | null) => (v == null ? undefined : `${v >= 0 ? '+' : ''}${v.toFixed(2)}`);

/** Names and values in two columns. An empty value shows as a dash. */
export function Facts({ facts }: { facts: [string, string | null | undefined][] }) {
  return (
    <dl className="grid grid-cols-[3.5rem_1fr] gap-x-2 gap-y-1.5 text-xs">
      {facts.map(([name, value]) => (
        <div key={name} className="contents">
          <dt className="text-muted">{name}</dt>
          {/* Keyed, because Chrome does not restyle the first letter when a dash turns into a word. */}
          <dd key={value} className="font-semibold first-letter:uppercase">
            {value || '–'}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** The column of cards beside a conversation. `children` go on top. */
export function RightPane({
  voice,
  sample,
  children,
}: {
  voice: Voice;
  sample?: boolean;
  children?: ReactNode;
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
        <Facts
          facts={[
            ['Action', voice.action],
            ['Tone', voice.tone],
            ['Speed', voice.speed?.toFixed(2)],
            ['Why', voice.why],
          ]}
        />
      </Card>
    </aside>
  );
}
