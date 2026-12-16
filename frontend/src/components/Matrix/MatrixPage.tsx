'use client';

import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { get, post } from '@/lib/api';
import type { Borrower } from '@/lib/borrowers';
import { cn } from '@/lib/cn';
import { type Facts, NOBODY, ProfileForm } from './ProfileForm';
import { STATES } from '@/lib/states';

interface ToneRow {
  id: string;
  voice: string;
  action: string;
  tone: string;
  speed: number | null;
}

interface Rows {
  inputs: string[];
  tones: ToneRow[];
  handoffs: { trigger: string; rule: string; off: string | null }[];
  traits: { trait: string; from: string; changes: string }[];
}

interface Second {
  input: string;
  action: string | null;
  tone: ToneRow | null;
  latched: boolean;
  notice: boolean;
  reason: string;
}

const STEPS = [1, 5, 10];
/** The state's colour for an input that is one; poor audio and the like have none. */
const stateOf = (input: string) =>
  Object.hasOwn(STATES, input) ? STATES[input as keyof typeof STATES] : null;
const PANEL = 'rounded-card bg-surface p-3';
const CELL = 'border-t border-line-soft px-2 py-1.75 text-left align-top';

/** The decision table, and a strip to run it second by second. Every answer comes from the backend's real rules. */
export function MatrixPage() {
  const [rows, setRows] = useState<Rows | null>(null);
  const [seconds, setSeconds] = useState<Second[]>([]);
  const [step, setStep] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [borrowers, setBorrowers] = useState<Borrower[]>([]);
  /** Whose profile the strip runs with: an id, 'custom', or '' for none. The form shows their facts. */
  const [who, setWho] = useState('');
  const [facts, setFacts] = useState<Facts>(NOBODY);
  const [picks, setPicks] = useState(0);
  const [found, setFound] = useState<{ traits: Borrower['traits']; changes: string[] }>({
    traits: [],
    changes: [],
  });
  const inputs = useRef<string[]>([]);
  const chosen = useRef<{ who: string; facts: Facts }>({ who: '', facts: NOBODY });
  /** How long the strip was before each click, for Undo. */
  const before = useRef<number[]>([]);

  useEffect(() => {
    get<Rows>('matrix')
      .then(setRows)
      .catch((e: Error) => setError(e.message));
    get<Borrower[]>('borrowers')
      .then(setBorrowers)
      .catch(() => {}); // without them the strip still runs with no profile
  }, []);

  const run = async (next: string[]) => {
    inputs.current = next;
    try {
      const asked = chosen.current;
      const reply = await post<{ seconds: Second[] } & typeof found>('matrix/run', {
        inputs: next,
        ...(asked.who === 'custom' ? { profile: asked.facts } : { borrower: asked.who || null }),
      });
      // a later click has already replaced this one
      if (inputs.current !== next || chosen.current !== asked) return;
      setFound(reply);
      setSeconds(reply.seconds);
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  /** The same seconds again, for someone else or with other facts. */
  const change = (id: string, next: Facts) => {
    chosen.current = { who: id, facts: next };
    setWho(id);
    setFacts(next);
    void run(inputs.current);
  };

  /** A borrower fills the form with their facts; "Custom" keeps what is in it. */
  const pick = (id: string) => {
    setPicks((n) => n + 1);
    const b = borrowers.find((x) => x.borrower_id === id);
    if (!b) return change(id, id === 'custom' ? facts : NOBODY);
    const { age, broken_promises, segment, vulnerable } = b;
    change(id, { age, broken_promises, segment, vulnerable });
  };

  const last = seconds.at(-1);
  const lockedAt = seconds.findIndex((s) => s.latched) + 1;

  return (
    <div className="h-full overflow-auto">
      <div className="mx-auto flex max-w-300 flex-col gap-3 pb-6">
        <header>
          <h1 className="text-lg font-extrabold">Matrix: from voice to decision</h1>
          <p className="text-xs text-muted">
            How the borrower sounds decides the agent&apos;s tone, or hands the call to a person. Words are
            never used.
          </p>
        </header>

        {error && (
          <p
            role="alert"
            className="rounded-card bg-alert-soft px-3 py-2 text-xs font-semibold text-alert-ink"
          >
            {error}
          </p>
        )}

        {rows && (
          <>
            <ProfileForm
              borrowers={borrowers}
              who={who}
              facts={facts}
              picks={picks}
              traits={found.traits}
              changes={found.changes}
              rules={rows.traits}
              onPick={pick}
              onEdit={(next) => change('custom', next)}
            />

            <section className={cn(PANEL, 'flex flex-col gap-3')}>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="mr-auto text-sm font-bold">Try it</h2>
                <span className="text-2xs text-muted">Each click adds</span>
                {STEPS.map((n) => (
                  <Button
                    key={n}
                    size="sm"
                    variant={n === step ? 'primary' : 'outline'}
                    aria-pressed={n === step}
                    onClick={() => setStep(n)}
                  >
                    {n} s
                  </Button>
                ))}
                <Button
                  size="sm"
                  variant="outline"
                  disabled={!seconds.length}
                  onClick={() => run(inputs.current.slice(0, before.current.pop() ?? 0))}
                >
                  Undo
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={!seconds.length}
                  onClick={() => {
                    before.current = [];
                    void run([]);
                  }}
                >
                  Start over
                </Button>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {rows.inputs.map((name) => (
                  <Button
                    key={name}
                    size="sm"
                    variant="outline"
                    className="first-letter:uppercase"
                    onClick={() => {
                      before.current.push(inputs.current.length);
                      void run([...inputs.current, ...Array<string>(step).fill(name)]);
                    }}
                  >
                    <span
                      aria-hidden
                      className="size-2 rounded-full"
                      style={{ backgroundColor: stateOf(name)?.colour ?? 'var(--color-muted)' }}
                    />
                    {name}
                  </Button>
                ))}
              </div>

              {last ? (
                <>
                  <ol className="flex flex-wrap gap-1" aria-label="Seconds so far">
                    {seconds.map((s, i) => (
                      <li
                        key={i}
                        title={`${i + 1} s: ${s.input} → ${s.action ?? 'no new action'}`}
                        className={cn(
                          'enter grid size-5 place-items-center rounded-sm text-2xs font-bold uppercase',
                          s.latched ? 'bg-distressed text-surface' : 'bg-surface-sunken text-ink-subtle',
                          !s.latched && s.tone?.id === 'persistent' && 'ring-2 ring-accent-strong ring-inset',
                          !s.latched && s.notice && 'ring-2 ring-distressed ring-inset',
                        )}
                        style={
                          !s.latched && stateOf(s.input)
                            ? {
                                backgroundColor: `var(--color-${s.input}-soft)`,
                                color: stateOf(s.input)!.ink,
                              }
                            : undefined
                        }
                      >
                        {s.input[0]}
                      </li>
                    ))}
                  </ol>
                  <p className="text-2xs text-muted">Red: locked. Red ring: a person told. Blue ring: the firmer tone.</p>
                  <p className="flex flex-wrap items-center gap-2 text-sm" aria-live="polite">
                    <span className="font-mono text-2xs text-muted">second {seconds.length}</span>
                    {last.latched ? (
                      <>
                        <Tag tone="danger">Locked at {lockedAt} s</Tag>
                        <strong>Hand off to a human</strong>
                      </>
                    ) : (
                      <>
                        {last.notice && <Tag tone="alert">Person told</Tag>}
                        <strong className="first-letter:uppercase">{last.action ?? 'no new action'}</strong>
                        <span>
                          Tone: {last.tone?.tone} · speed {last.tone?.speed}
                        </span>
                      </>
                    )}
                    <span className="w-full text-xs text-muted">{last.reason}</span>
                  </p>
                </>
              ) : (
                <p className="text-xs text-muted">
                  Click how the borrower sounds, second by second. The agent always wants to ask for payment.
                </p>
              )}
            </section>

            <section className={PANEL}>
              <h2 className="mb-2 text-sm font-bold">Tone changes</h2>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="text-2xs text-muted">
                      {['Voice', 'Action', 'Tone given to the agent', 'Speed'].map((title) => (
                        <th key={title} className="px-2 pb-1.5 text-left font-bold">
                          {title}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.tones.map((row) => {
                      const now = row.id === last?.tone?.id;
                      return (
                        <tr
                          key={row.id}
                          aria-current={now || undefined}
                          className={cn('transition-colors', now && 'bg-accent-soft')}
                        >
                          <td className={cn(CELL, 'font-semibold')}>{row.voice}</td>
                          <td className={cn(CELL, 'first-letter:uppercase')}>{row.action}</td>
                          <td className={cn(CELL, 'first-letter:uppercase')}>{row.tone}</td>
                          <td className={cn(CELL, 'font-mono')}>{row.speed?.toFixed(2) ?? 'same'}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>

            <section className={PANEL}>
              <h2 className="text-sm font-bold">What a borrower&apos;s profile changes</h2>
              <p className="mb-2 text-2xs text-muted">
                Never the scores, and never when pressure opens. Nothing here makes a handoff harder to reach.
              </p>
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="text-2xs text-muted">
                    {['Trait', 'From', 'Changes'].map((title) => (
                      <th key={title} className="px-2 pb-1.5 text-left font-bold">
                        {title}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.traits?.map(({ trait, from, changes }) => (
                    <tr key={trait}>
                      <td className={cn(CELL, 'font-semibold')}>{trait}</td>
                      <td className={CELL}>{from}</td>
                      <td className={CELL}>{changes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className={PANEL}>
              <h2 className="text-sm font-bold">Handoff to a person</h2>
              <p className="mb-2 text-2xs text-muted">Any one of these locks the call until it ends.</p>
              <table className="w-full border-collapse text-xs">
                <tbody>
                  {rows.handoffs.map(({ trigger, rule, off }) => (
                    <tr key={trigger} className={cn(off && 'text-muted')}>
                      <td className={cn(CELL, 'font-semibold')}>{trigger}</td>
                      <td className={CELL}>{rule}</td>
                      <td className={cn(CELL, 'text-right')}>{off && <Tag>Off: {off}</Tag>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
