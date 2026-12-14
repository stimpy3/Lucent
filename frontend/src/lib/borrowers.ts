/** A made-up borrower, as GET /borrowers sends them. */
export interface Borrower {
  borrower_id: string;
  name: string;
  age: number;
  city: string;
  loan_type: string;
  emi: number;
  overdue: number;
  days_late: number;
  broken_promises: number;
  segment: 'retail' | 'hni';
  vulnerable: boolean;
  /** Earlier contacts, newest first. */
  history: { date: string; summary: string }[];
  /** Worked out from the facts above. */
  traits: ('senior' | 'unlikely' | 'hni' | 'vulnerable')[];
  /** What the matrix does differently for them, one line each. */
  changes: string[];
}

export const TRAITS: Record<Borrower['traits'][number], string> = {
  senior: 'Senior citizen',
  unlikely: 'Unlikely to pay on time',
  hni: 'HNI',
  vulnerable: 'Vulnerable',
};

export const rupees = (amount: number) => `₹${amount.toLocaleString('en-IN')}`;
