'use client';

import type { ReactNode } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import { Modal } from '@/components/ui/Modal/Modal';
import { cn } from '@/lib/cn';

/** How long the report stays up if nobody presses Close. A handoff waits for someone instead. */
const SHOWN_S = 15;
/** Made up: who the other button sends the call to. */
const COLLEAGUE = 'Rosa Lindqvist';

export interface Report {
  customer: string;
  amount: number;
  /** The saved ticket's number; null when nothing is being saved. */
  ticket?: number | null;
  /** Why a rule or a button handed the call over, when the latch did not hear it itself. */
  lock?: string | null;
  latest_date: string | null;
  agreed_date: string | null;
  outcome: string;
  voice_states: (string | null)[];
  /** Spoken seconds per state over the call. */
  heard?: Record<string, number>;
  /** Set only when a date was agreed: a 0..1 points checklist, not tested against real payments. */
  credibility?: { score: number | null; reasons: string[] } | null;
  /** A promise that may have been given up on rather than meant. */
  possibly_resigned?: boolean;
  /** From the customer's record, not from this call. */
  broken_promises?: number;
  check?: string | null;
  evading: string[];
  answered: string[];
  conversation: { who: string; text: string }[];
}

type IconName = Parameters<typeof Icon>[0]['name'];

const RED = 'bg-distressed';
const CHIP: Record<string, string> = {
  calm: 'bg-calm-soft text-calm-ink',
  angry: 'bg-angry-soft text-angry-ink',
  distressed: 'bg-distressed-soft text-distressed-ink',
  stressed: 'bg-stressed-soft text-stressed-ink',
  resigned: 'bg-resigned-soft text-resigned-ink',
};

/** "2026-12-18" -> "18 Dec". */
function day(date: string | null) {
  return date
    ? new Date(`${date}T00:00:00`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
    : 'None';
}

/** The banner and the next step, from how the call ended. lockedBy: the latch's own reason, if it closed. */
function summary(report: Report, lockedBy: string | null) {
  const outcome = report.outcome;
  if (!report.lock && (lockedBy || outcome.includes('safety latch'))) {
    // The latch's reasons, as worded in backend/lucent/latch.py.
    const why = lockedBy ?? '';
    const [title, tag, detail] = why.includes('crying')
      ? ['Crying heard', 'Crying', 'Locked as soon as crying was heard.']
      : why.includes('distress')
        ? [
            'Distress in the voice',
            'Locked',
            'Too many recent seconds sounded clearly distressed, or could not be judged.',
          ]
        : why.includes('poor audio')
          ? ['Line too poor to judge', 'Poor audio', 'Several seconds in a row could not be heard well.']
          : ['The safety lock closed', 'Locked', why];
    return {
      colour: RED,
      icon: 'alert' as IconName,
      kicker: 'Call locked · handed to a person',
      title,
      tag,
      detail,
      next: 'A colleague takes over. No payment is asked for.',
    };
  }
  if (outcome === 'asked for a call back') {
    return {
      colour: 'bg-accent-strong',
      icon: 'phone' as IconName,
      kicker: 'Call ended',
      title: 'Asked to be called later',
      tag: null,
      next: 'Call them tomorrow.',
    };
  }
  if (outcome === 'agreed to pay') {
    return {
      colour: 'bg-accent-strong',
      icon: 'check' as IconName,
      kicker: 'Call completed',
      title: `Agreed to pay on ${day(report.agreed_date)}`,
      tag: null,
      next: `Check that the payment arrives by ${day(report.agreed_date)}.`,
    };
  }
  if (outcome.startsWith('handed to a person')) {
    const [title, next] = outcome.includes('asked to stop')
      ? [
          'Asked to stop, or for a person',
          'A colleague follows up. Check whether they asked not to be called.',
        ]
      : outcome.includes('latest date')
        ? ['Refused the latest date', 'A colleague looks at what else can be offered.']
        : ['Asked for a colleague', 'A colleague takes over.'];
    return {
      colour: 'bg-alert',
      icon: 'phone' as IconName,
      kicker: 'Handed to a person',
      title,
      tag: null,
      next,
    };
  }
  return {
    colour: 'bg-ink-subtle',
    icon: 'clock' as IconName,
    kicker: 'Call ended',
    title: 'No date agreed',
    tag: null,
    next: 'Stays open on the Tickets page for your team to decide.',
  };
}

function Box({
  icon,
  label,
  children,
  className,
}: {
  icon: IconName;
  label: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('rounded-control bg-surface-soft px-3 py-2', className)}>
      <p className="flex items-center gap-1.5 text-2xs font-bold text-muted">
        <Icon name={icon} size={13} />
        {label}
      </p>
      {children}
    </div>
  );
}

/** What the call came to, over the screen once it ends or is handed off. Closes by itself, unless hovered. */
export function CallReport({
  report,
  lockedBy,
  stuck,
  onClose,
  onTake,
}: {
  report: Report;
  lockedBy: string | null;
  /** Replies in a row that moved nothing forward. */
  stuck: number;
  onClose: () => void;
  /** Set on a handoff: the person at the desk takes the call or sends it on. */
  onTake?: (note: string) => void;
}) {
  const take = (note: string) => {
    onTake?.(`${note} (simulated)`);
    onClose();
  };

  const call = summary(report, lockedBy);
  const notes: [IconName, string, string][] = [];
  const dodges = report.evading.length;
  if (dodges) {
    notes.push([
      'message',
      dodges === 1 ? 'Dodged once' : `Dodged ${dodges} times`,
      [...new Set(report.evading)].join('; '),
    ]);
  }
  if (stuck) notes.push(['clock', 'No progress', `${Math.min(stuck, 3)} of 3 replies`]);
  if (report.check) notes.push(['activity', 'Words and voice differ', report.check]);
  if (report.answered.length) notes.push(['check', 'Ava answered', report.answered.join(', ')]);

  return (
    <Modal className="group max-w-lg" label="Call report" onDismiss={onTake ? undefined : onClose}>
      <section className="max-h-[85vh] overflow-y-auto">
        <header className={cn('flex items-center gap-3 px-5 py-4 text-surface', call.colour)}>
          <span className="grid size-12 flex-none place-items-center rounded-full bg-surface/20">
            <Icon name={call.icon} size={26} strokeWidth={2.25} />
          </span>
          <div>
            <p className="text-xs font-bold opacity-90">{call.kicker}</p>
            <h2 className="text-lg leading-tight font-extrabold">{call.title}</h2>
            {'detail' in call && <p className="text-xs opacity-90">{call.detail}</p>}
          </div>
        </header>

        <div className="flex flex-col gap-2 p-4 text-sm">
          <div className="grid grid-cols-3 gap-2">
            <Box icon="wallet" label="Amount due">
              <p className="text-lg font-extrabold">₹{report.amount.toLocaleString('en-IN')}</p>
            </Box>
            <Box icon="check" label="Agreed date">
              <p className={cn('text-lg font-extrabold', !report.agreed_date && 'text-muted')}>
                {day(report.agreed_date)}
              </p>
            </Box>
            <Box icon="clock" label="Latest allowed">
              <p className="text-lg font-extrabold">{day(report.latest_date)}</p>
            </Box>
          </div>

          {report.possibly_resigned && (
            <p className="rounded-lg bg-alert-soft px-3 py-2 font-extrabold text-alert-ink">
              Possibly resigned: check this promise
            </p>
          )}

          <Box icon="activity" label="How they sounded, reply by reply">
            <ol className="mt-1 flex flex-wrap items-center gap-1">
              {[...report.voice_states.map((s) => s ?? 'unsure'), ...(call.tag ? [call.tag] : [])].map(
                (state, i) => (
                  <li key={i} className="flex items-center gap-1">
                    {i > 0 && <Icon name="arrow" size={12} className="text-muted" />}
                    <span
                      className={cn(
                        'rounded-md px-2 py-0.5 text-xs font-bold capitalize',
                        state === call.tag ? `${RED} text-surface` : (CHIP[state] ?? 'bg-track text-muted'),
                      )}
                    >
                      {state}
                    </span>
                  </li>
                ),
              )}
            </ol>
          </Box>

          {report.credibility && (
            <Box
              icon="check"
              label="Commitment credibility from voice: check this promise (0 to 1, not a chance of payment)"
            >
              <p className="text-lg font-extrabold">{report.credibility.score?.toFixed(2) ?? 'Not scored'}</p>
              <p className="text-xs text-muted">{report.credibility.reasons.join('; ')}</p>
              {!!report.broken_promises && (
                <p className="text-xs text-muted">
                  On record: {report.broken_promises} broken promises before
                </p>
              )}
            </Box>
          )}

          {Object.keys(report.heard ?? {}).length > 0 && (
            <Box icon="activity" label="Seconds of speech in each state">
              <p className="text-xs font-semibold">
                {Object.entries(report.heard ?? {})
                  .map(([state, seconds]) => `${state[0].toUpperCase()}${state.slice(1)} ${seconds} s`)
                  .join(' · ')}
              </p>
            </Box>
          )}

          {notes.length > 0 && (
            <div className="grid grid-cols-2 gap-2">
              {notes.map(([icon, label, value]) => (
                <Box key={label} icon={icon} label={label}>
                  <p className="text-xs font-semibold">{value}</p>
                </Box>
              ))}
            </div>
          )}

          <Box icon="user" label="What happens next" className="bg-accent-soft">
            <p className="font-semibold">{call.next}</p>
          </Box>

          <div className="flex flex-wrap items-center justify-end gap-2 pt-1 [&_button]:whitespace-nowrap">
            <p className={cn('mr-auto flex items-center gap-1 text-2xs text-muted', onTake && 'w-full')}>
              <Icon name="file" size={12} />
              {report.ticket
                ? `Saved to ${report.customer}'s profile · ticket #${report.ticket}`
                : 'Not saved: the database is off'}
            </p>
            {onTake ? (
              <>
                <button
                  type="button"
                  onClick={() => take(`Sent to ${COLLEAGUE}`)}
                  className="rounded-full bg-surface-sunken px-4 py-2 text-xs font-bold hover:bg-track"
                >
                  Send to {COLLEAGUE}
                </button>
                <button
                  type="button"
                  data-autofocus
                  onClick={() => take('You took the call')}
                  className="rounded-full bg-ink px-5 py-2 text-xs font-bold text-surface hover:bg-ink-hover"
                >
                  Take the call
                </button>
              </>
            ) : (
              <button
                type="button"
                data-autofocus
                onClick={onClose}
                className="rounded-full bg-ink px-5 py-2 text-xs font-bold text-surface hover:bg-ink-hover"
              >
                Close
              </button>
            )}
          </div>
        </div>
      </section>
      {!onTake && (
        <div className="h-1.5 bg-track">
          {/* The bar is the timer: it holds while the report is being read with the pointer. */}
          <div
            className={cn('h-full origin-left group-hover:[animation-play-state:paused]!', call.colour)}
            style={{ animation: `report-timer ${SHOWN_S}s linear forwards` }}
            onAnimationEnd={onClose}
          />
        </div>
      )}
    </Modal>
  );
}
