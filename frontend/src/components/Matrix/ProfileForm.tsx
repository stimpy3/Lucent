import { Button } from '@/components/ui/Button/Button';
import { Tag } from '@/components/ui/Tag/Tag';
import { type Borrower, TRAITS } from '@/lib/borrowers';
import { cn } from '@/lib/cn';

/** The facts the matrix reads about a borrower; nothing else about them matters to it. */
export interface Facts {
  age: number;
  broken_promises: number;
  segment: 'retail' | 'hni';
  vulnerable: boolean;
}

export const NOBODY: Facts = { age: 35, broken_promises: 0, segment: 'retail', vulnerable: false };

const LIMITS = { age: [18, 100], broken_promises: [0, 10] } as const;
const FIELD = 'rounded-control border border-line bg-surface px-2 py-1 text-sm';

interface Props {
  borrowers: Borrower[];
  /** A borrower's id, 'custom' for a made-up one, or '' for no profile. */
  who: string;
  facts: Facts;
  /** Counts picks, so the number boxes show the picked facts without losing focus while typed in. */
  picks: number;
  /** What the facts make them, and what that changes: both worked out by the backend. */
  traits: Borrower['traits'];
  changes: string[];
  /** Where each trait comes from, as the backend says it. */
  rules: { trait: string; from: string }[];
  onPick: (who: string) => void;
  onEdit: (facts: Facts) => void;
}

export function ProfileForm({ borrowers, who, facts, picks, traits, changes, rules, onPick, onEdit }: Props) {
  const rule = (id: keyof typeof TRAITS) => rules.find((r) => r.trait === TRAITS[id])?.from;
  const field = (label: string, id: keyof typeof TRAITS, control: React.ReactNode) => (
    <label className="flex flex-col items-start gap-1">
      <span className="text-xs font-bold">{label}</span>
      {control}
      <span className="text-2xs text-muted">
        {TRAITS[id]}: {rule(id)}
      </span>
    </label>
  );
  const number = (name: keyof typeof LIMITS) => (
    <input
      type="number"
      className={cn(FIELD, 'w-24 font-mono')}
      min={LIMITS[name][0]}
      max={LIMITS[name][1]}
      // Kept as typed until it is in range, so "65" can be typed one digit at a time.
      key={`${name} ${picks}`}
      defaultValue={facts[name]}
      onChange={(e) => {
        const n = e.target.valueAsNumber;
        if (Number.isInteger(n) && n >= LIMITS[name][0] && n <= LIMITS[name][1])
          onEdit({ ...facts, [name]: n });
      }}
      onBlur={(e) => (e.target.value = String(facts[name]))}
    />
  );
  const options = [
    { borrower_id: '', name: 'No profile' },
    ...borrowers,
    { borrower_id: 'custom', name: 'Custom' },
  ];

  return (
    <form
      className="flex flex-col gap-3 rounded-card border border-line bg-surface p-3"
      onSubmit={(e) => e.preventDefault()}
    >
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto text-sm font-bold">Who is being called</h2>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Borrower profile">
          {options.map((o) => (
            <Button
              key={o.borrower_id}
              size="sm"
              variant={o.borrower_id === who ? 'primary' : 'outline'}
              aria-pressed={o.borrower_id === who}
              onClick={() => onPick(o.borrower_id)}
            >
              {o.name}
            </Button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {field('Age', 'senior', number('age'))}
        {field('Broken promises', 'unlikely', number('broken_promises'))}
        {field(
          'Segment',
          'hni',
          <select
            className={cn(FIELD, 'w-24')}
            value={facts.segment}
            onChange={(e) => onEdit({ ...facts, segment: e.target.value as Facts['segment'] })}
          >
            <option value="retail">Retail</option>
            <option value="hni">HNI</option>
          </select>,
        )}
        {field(
          'Vulnerable',
          'vulnerable',
          <input
            type="checkbox"
            className="my-1.5 size-4"
            checked={facts.vulnerable}
            onChange={(e) => onEdit({ ...facts, vulnerable: e.target.checked })}
          />,
        )}
      </div>

      <div className="flex flex-col gap-1.5 border-t border-line-soft pt-2" aria-live="polite">
        {traits.length > 0 ? (
          <>
            <div className="flex flex-wrap gap-1.5">
              {traits.map((t) => (
                <Tag key={t} tone={t === 'vulnerable' ? 'alert' : 'accent'}>
                  {TRAITS[t]}
                </Tag>
              ))}
            </div>
            <ul className="list-disc pl-4 text-xs">
              {changes.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </>
        ) : (
          <p className="text-xs text-muted">Same as no profile.</p>
        )}
      </div>
    </form>
  );
}
