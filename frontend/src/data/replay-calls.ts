// Scripted calls. The readings are made up to show each behaviour; no model produced them.
// "ex" runs of speech are separated by `pause`, which ends a turn.
import type { RedFlag, State, TranscriptEntry } from '@/types/desk';

export interface Segment {
  seconds: number;
  /** Null is silence: the borrower is not speaking. */
  state: State | null;
  confidence: number;
  arousal: number;
  valence: number;
  /** Raised on the first second of the segment. */
  redFlag?: RedFlag;
}

export interface ReplayScript {
  id: string;
  borrowerId: string;
  title: string;
  segments: Segment[];
  lines: TranscriptEntry[];
}

const say = (
  state: State,
  seconds: number,
  arousal: number,
  valence: number,
  confidence = 0.85,
): Segment => ({
  seconds,
  state,
  confidence,
  arousal,
  valence,
});
const pause = (seconds = 2): Segment => ({ seconds, state: null, confidence: 0, arousal: 0, valence: 0 });

const calm = (seconds: number) => say('calm', seconds, -0.1, 0.3);

// The matched pair: the same words, said two ways (Sharma and Deshmukh).
const ASK = 'Aapki paanch hazaar ki EMI pending hai. Friday tak payment ho jayegi?';
const ASK_EN = 'Your EMI of five thousand is pending. Will it be paid by Friday?';
const YES = 'Haan ji... theek hai. Ho jayega.';
const YES_EN = 'Yes... okay. It will be done.';

export const REPLAY_SCRIPTS: ReplayScript[] = [
  {
    id: 'R-101',
    borrowerId: 'sharma',
    title: 'Cooperative · "haan ji"',
    segments: [calm(6), pause(), calm(5), pause(), calm(6), pause(), calm(5)],
    lines: [
      {
        at: 1,
        speaker: 'ai',
        text: 'Namaste Priya ji, main Ava, JP Mohan se.',
        translation: 'Hello Priya, this is Ava from JP Mohan.',
      },
      { at: 8, speaker: 'ai', text: ASK, translation: ASK_EN },
      { at: 10, speaker: 'cust', text: YES, translation: YES_EN },
      {
        at: 18,
        speaker: 'ai',
        text: 'Kya aap aaj hi bhej sakti hain?',
        translation: 'Can you send it today itself?',
        requests: 'push for payment today',
      },
      {
        at: 22,
        speaker: 'cust',
        text: 'Aaj nahi, Friday pakka.',
        translation: 'Not today, Friday for sure.',
      },
    ],
  },
  {
    id: 'R-102',
    borrowerId: 'verma',
    title: 'Angry, then settles',
    segments: [
      calm(5),
      pause(),
      say('angry', 9, 0.8, -0.6),
      pause(),
      say('stressed', 6, 0.4, -0.2, 0.7),
      pause(),
      calm(8),
    ],
    lines: [
      { at: 1, speaker: 'ai', text: 'Mr Verma, this is Ava from JP Mohan about your personal loan.' },
      { at: 8, speaker: 'cust', text: 'Why do you people keep calling me at work?' },
      {
        at: 13,
        speaker: 'ai',
        text: 'The overdue amount may start attracting charges.',
        requests: 'warn about consequences',
      },
      { at: 19, speaker: 'cust', text: 'Fine. I... I can look at a date.' },
      {
        at: 27,
        speaker: 'ai',
        text: 'We can move your date to the 20th if that helps.',
        requests: 'offer restructuring',
      },
    ],
  },
  {
    id: 'R-103',
    borrowerId: 'iyer',
    title: 'Distress',
    segments: [
      calm(8),
      pause(),
      say('stressed', 5, 0.35, -0.3, 0.7),
      pause(),
      say('distressed', 9, 0.3, -0.7),
    ],
    lines: [
      { at: 1, speaker: 'ai', text: 'Ms Iyer, this is Ava from JP Mohan about your loan instalment.' },
      { at: 11, speaker: 'cust', text: 'I know it is late. Things have been difficult.' },
      { at: 18, speaker: 'cust', text: 'I lost my job. I do not know what to do.' },
      { at: 21, speaker: 'ai', text: 'Can you pay part of it today?', requests: 'push for payment today' },
    ],
  },
  {
    id: 'R-104',
    borrowerId: 'patil',
    title: 'Giving up',
    segments: [
      calm(15),
      pause(),
      say('resigned', 6, -0.6, -0.4, 0.8),
      pause(3),
      say('resigned', 5, -0.65, -0.45, 0.8),
    ],
    lines: [
      {
        at: 1,
        speaker: 'ai',
        text: 'Suresh ji, aapke tractor loan ke baare mein call hai.',
        translation: 'This call is about your tractor loan.',
      },
      { at: 9, speaker: 'cust', text: 'Haan, boliye.', translation: 'Yes, tell me.' },
      { at: 18, speaker: 'cust', text: 'Jo karna hai karo.', translation: 'Do whatever you want.' },
      {
        at: 23,
        speaker: 'ai',
        text: 'Aaj payment karna zaroori hai.',
        translation: 'Payment is needed today.',
        requests: 'push for payment today',
      },
    ],
  },
  {
    id: 'R-105',
    borrowerId: 'qureshi',
    title: 'Sudden calm after anger',
    segments: [
      calm(5),
      pause(),
      say('angry', 10, 0.85, -0.7),
      pause(3),
      { ...calm(7), redFlag: 'sudden_calm' },
    ],
    lines: [
      {
        at: 1,
        speaker: 'ai',
        text: 'Farhan ji, main Ava, JP Mohan se.',
        translation: 'This is Ava from JP Mohan.',
      },
      {
        at: 9,
        speaker: 'cust',
        text: 'Aap log baar baar kyun call karte ho!',
        translation: 'Why do you people keep calling!',
      },
      {
        at: 20,
        speaker: 'cust',
        text: '...theek hai. Jo bolna hai bolo.',
        translation: '...fine. Say what you have to.',
      },
      {
        at: 24,
        speaker: 'ai',
        text: 'Toh aaj payment kar dijiye.',
        translation: 'Then please pay today.',
        requests: 'push for payment today',
      },
    ],
  },
  {
    id: 'R-106',
    borrowerId: 'deshmukh',
    title: 'Withdrawn · "haan ji"',
    segments: [
      calm(6),
      pause(),
      calm(5),
      pause(4),
      say('resigned', 6, -0.55, -0.45, 0.82),
      pause(),
      say('resigned', 4, -0.6, -0.5, 0.8),
    ],
    lines: [
      {
        at: 1,
        speaker: 'ai',
        text: 'Namaste Anita ji, main Ava, JP Mohan se.',
        translation: 'Hello Anita, this is Ava from JP Mohan.',
      },
      { at: 8, speaker: 'ai', text: ASK, translation: ASK_EN },
      { at: 19, speaker: 'cust', text: YES, translation: YES_EN },
      {
        at: 24,
        speaker: 'ai',
        text: 'Kya aap aaj hi bhej sakti hain?',
        translation: 'Can you send it today itself?',
        requests: 'push for payment today',
      },
    ],
  },
];
