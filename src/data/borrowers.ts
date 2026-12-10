// Fictional borrowers. No real customer or personal data.
export interface Borrower {
  id: string;
  name: string;
  initials: string;
  language: string;
  city: string;
  loan: { type: string; emi: number; overdue: number; daysPastDue: number };
  consent: boolean;
}

const borrower = (
  id: string,
  name: string,
  initials: string,
  language: string,
  city: string,
  type: string,
  emi: number,
  overdue: number,
  daysPastDue: number,
): Borrower => ({
  id,
  name,
  initials,
  language,
  city,
  loan: { type, emi, overdue, daysPastDue },
  consent: true,
});

export const BORROWERS: Record<string, Borrower> = Object.fromEntries(
  [
    borrower('sharma', 'Priya Sharma', 'PS', 'Hindi', 'Jaipur', 'Two-wheeler loan', 5000, 5000, 12),
    borrower('verma', 'Rahul Verma', 'RV', 'Indian English', 'Pune', 'Personal loan', 8400, 16800, 41),
    borrower('iyer', 'Meena Iyer', 'MI', 'Indian English', 'Chennai', 'Personal loan', 6200, 18600, 68),
    borrower('patil', 'Suresh Patil', 'SP', 'Hindi', 'Nashik', 'Tractor loan', 11500, 34500, 92),
    borrower('qureshi', 'Farhan Qureshi', 'FQ', 'Hindi', 'Lucknow', 'Consumer durable loan', 3100, 9300, 63),
    borrower('deshmukh', 'Anita Deshmukh', 'AD', 'Hindi', 'Nagpur', 'Two-wheeler loan', 5000, 10000, 44),
  ].map((b) => [b.id, b]),
);
