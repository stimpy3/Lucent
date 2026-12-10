// What a specialist can do to a call, and what the screens read from it. Pure: no React, no store.
import type { TagTone } from '@/components/ui/Tag/Tag';
import { AI_AGENT_NAME } from '@/config';
import { BORROWERS } from '@/data/borrowers';
import { formatDuration } from '@/lib/format';
import type { ReplayCall } from '@/lib/sources/replay';
import type { Action, CollectorTone, DeskCall, State, TranscriptEntry } from '@/types/desk';

export const borrowerOf = (call: DeskCall) => (call.borrowerId ? BORROWERS[call.borrowerId] : undefined);
export const callerName = (call: DeskCall) => borrowerOf(call)?.name ?? 'Live line';
export const callerInitials = (call: DeskCall) => borrowerOf(call)?.initials ?? 'LL';
export const elapsed = (call: DeskCall) => call.records.at(-1)?.t ?? 0;

export const isReplay = (call: DeskCall): call is ReplayCall => call.source === 'replay';
/** Nothing has happened on this line yet. */
export const isIdle = (call: DeskCall) => call.records.length === 0 && !call.latched;
export const isOnTheLine = (call: DeskCall) => call.status !== 'ended' && !isIdle(call);

export const needsPerson = (call: DeskCall) => call.status === 'pending';
export const isBotHandled = (call: DeskCall) => call.status === 'ai' || call.status === 'pending';

export function deskStatus(call: DeskCall): { label: string; tone: TagTone } {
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

/** Needs-a-person first (longest waiting first), then latched calls. */
export const byUrgency = (a: DeskCall, b: DeskCall) =>
  Number(needsPerson(b)) - Number(needsPerson(a)) ||
  Number(b.latched) - Number(a.latched) ||
  Number(b.source === 'live' && !isIdle(b)) - Number(a.source === 'live' && !isIdle(a)) ||
  (a.latchedAt ?? 0) - (b.latchedAt ?? 0);

/** Flags that are shown but do not lock the call, with the second each was first raised. */
export function notedFlags(call: Pick<DeskCall, 'records'>): { label: string; at: number }[] {
  const labels = { sudden_calm: 'Sudden calm after anger', no_response: 'No reply to a question' };
  return Object.entries(labels).flatMap(([flag, label]) => {
    const first = call.records.find((r) => (r.speech ? r.reading.red_flag : r.red_flag) === flag);
    return first ? [{ label, at: first.t }] : [];
  });
}

/** The action in force now, or null before anyone has spoken. */
export function currentAction(call: DeskCall): Action | null {
  if (call.latched) return 'hand off to a human';
  return call.records.findLast((r) => r.speech)?.action ?? null;
}

const addNote = <T extends DeskCall>(
  call: T,
  speaker: TranscriptEntry['speaker'],
  text: string,
  tone?: CollectorTone,
): T => ({
  ...call,
  notes: [...call.notes, { at: elapsed(call), speaker, text, tone }],
});

const endSpan = (call: DeskCall) =>
  call.humanSpans.map((span) => (span.to === null ? { ...span, to: elapsed(call) } : span));

export function join<T extends DeskCall>(call: T, agent: string): T {
  if (call.status === 'ended' || call.status === 'human') return call;
  const joined: T = {
    ...call,
    status: 'human',
    agent,
    humanSpans: [...call.humanSpans, { from: elapsed(call), to: null }],
  };
  return addNote(joined, 'sys', `${agent} joined · ${AI_AGENT_NAME} moved to assist mode`);
}

/** The bot may not have a latched call back. */
export function handBack<T extends DeskCall>(call: T): T {
  if (call.status !== 'human' || call.latched) return call;
  const back: T = { ...call, status: 'ai', humanSpans: endSpan(call) };
  return addNote(back, 'sys', `${call.agent} left · ${AI_AGENT_NAME} resumed`);
}

export function resolve<T extends DeskCall>(call: T): T {
  if (call.status === 'ended') return call;
  return addNote({ ...call, status: 'ended' }, 'sys', `Call ended · resolved by ${call.agent}`);
}

/** A note to the bot. It changes nothing about what the bot is allowed to do. */
export const guide = <T extends DeskCall>(call: T, text: string): T =>
  addNote(call, 'sys', `Guidance to ${AI_AGENT_NAME}: “${text}”`);

export const say = <T extends DeskCall>(call: T, text: string, tone?: CollectorTone): T =>
  addNote(call, 'agent', text, tone);

/** The collector has spoken in a pressuring tone on this call. It never touches the latch. */
export const hasPressuringTone = (call: DeskCall) => call.notes.some((note) => note.tone === 'pressuring');

export interface TranscriptItem extends TranscriptEntry {
  /** A pressure line the latch stopped the bot from saying. */
  blocked?: boolean;
  /** What the borrower sounded like while saying it. */
  state?: State;
}

/** What the transcript shows so far, oldest first. */
export function transcriptFor(call: DeskCall): TranscriptItem[] {
  const now = elapsed(call);
  const botMuted = (at: number) =>
    call.humanSpans.some((span) => at > span.from && (span.to === null || at <= span.to));

  const scripted: TranscriptItem[] = call.lines
    .filter((line) => line.at <= now && !(line.speaker === 'ai' && botMuted(line.at)))
    .map((line) => {
      const record = call.records[line.at - 1];
      const speech = record?.speech ? record : null;
      return {
        ...line,
        blocked: line.requests !== undefined && speech?.action !== line.requests,
        state: line.speaker === 'cust' ? speech?.reading.state : undefined,
      };
    });

  const latch: TranscriptItem[] =
    call.latchedAt === null
      ? []
      : [{ at: call.latchedAt, speaker: 'sys', text: `Locked to a person · ${call.reason}` }];

  return [...scripted, ...latch, ...call.notes].sort((a, b) => a.at - b.at);
}

/** "0:19" */
export const clock = (second: number) => formatDuration(second);
