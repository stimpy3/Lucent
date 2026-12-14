import { cn } from '@/lib/cn';

interface SegmentedControlProps<T extends string> {
  label: string;
  options: { id: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
}

export function SegmentedControl<T extends string>({
  label,
  options,
  value,
  onChange,
}: SegmentedControlProps<T>) {
  return (
    <div role="group" aria-label={label} className="flex gap-1 rounded-full bg-surface-sunken p-1">
      {options.map((option) => (
        <button
          key={option.id}
          type="button"
          aria-pressed={option.id === value}
          onClick={() => onChange(option.id)}
          className={cn(
            'rounded-full px-4 py-1.5 text-xs font-bold',
            option.id === value && 'bg-ink text-surface',
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
