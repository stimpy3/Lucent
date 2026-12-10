import { cn } from '@/lib/cn';

interface SegmentedControlProps<T extends string> {
  options: { id: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  /** Stretch the segments to fill the row. */
  stretch?: boolean;
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
  stretch,
}: SegmentedControlProps<T>) {
  return (
    <div className="flex gap-1 rounded-lg bg-surface-sunken p-0.75">
      {options.map((option) => (
        <button
          key={option.id}
          type="button"
          onClick={() => onChange(option.id)}
          className={cn(
            'rounded-md px-3.5 py-1.5 text-xs font-bold whitespace-nowrap',
            stretch && 'flex-1 px-0',
            option.id === value && 'bg-ink text-surface',
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
