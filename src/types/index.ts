export type Emotion = 'anger' | 'frustration' | 'anxiety' | 'confusion' | 'calm';
export type Readings = Record<Emotion, number>;

export type CustomerId =
  'okafor' | 'brennan' | 'natarajan' | 'ferreira' | 'reyes' | 'tanaka' | 'matsuda' | 'whitfield';

export type Speaker = 'sys' | 'ai' | 'cust' | 'agent';

export interface ScriptLine {
  speaker: Speaker;
  text: string;
  /** The customer's emotion readings at this point in the call. */
  readings?: Readings | null;
  /** Name of the specialist, for agent lines. */
  by?: string;
  asksForHuman?: boolean;
}

export type CallStatus = 'ai' | 'pending' | 'human' | 'ended';

export interface Call {
  id: string;
  customerId: CustomerId;
  topic: string;
  intent: string;
  durationSeconds: number;
  script: ScriptLine[];
  /** How many script lines have been spoken so far. */
  shownLines: number;
  status: CallStatus;
  agent?: string | null;
  /** Why the AI can't finish this call on its own. */
  blocker?: string;
  readings: Readings;
  escalation: number;
  escalationHistory: number[];
  alerted: boolean;
  dismissed: boolean;
  usedSuggestions: number[];
  completedActions: number[];
}

export interface Account {
  name: string;
  number: string;
  balance: string;
  note: string;
  warn?: boolean;
}

export interface Application {
  name: string;
  date: string;
  status: string;
}

export interface Issue {
  id: string;
  name: string;
  date: string;
  status: string;
}

export interface Transaction {
  date: string;
  description: string;
  account: string;
  amount: string;
  disputed?: boolean;
}

export interface ContactEntry {
  date: string;
  channel: string;
  summary: string;
  peak: string;
  peakLevel: number;
}

export interface Customer {
  name: string;
  initials: string;
  reference: string;
  since: string;
  segment: string;
  city: string;
  contact: string;
  phone: string;
  email: string;
  accounts: Account[];
  applications: Application[];
  issues: Issue[];
  transactions?: Transaction[];
  history?: ContactEntry[];
}

export interface Suggestion {
  text: string;
  reason: string;
  sources: string[];
  /** Optional system action the specialist can trigger, such as approving a credit. */
  action?: string;
  actionNote?: string;
  reply: ScriptLine;
}

export type TicketGroup = 'overdue' | 'today' | 'upcoming' | 'waiting';

export interface Ticket {
  id: string;
  customerId: CustomerId;
  subject: string;
  promise: string;
  by: string;
  byAi: boolean;
  created: string;
  due: string;
  group: TicketGroup;
  owner: string;
  emotionAtClose: string;
  /** Transcript excerpt as [speaker, text] pairs. */
  context: [string, string][];
}
