'use client';

import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Icon } from '@/components/ui/Icon/Icon';
import { cn } from '@/lib/cn';

/** A choice from a short list. Closes on a pick, a click outside or Escape; arrow keys move in the list. */
export function Dropdown<T extends { id: string }>({
  label,
  items,
  value,
  onChange,
  show,
  row,
  disabled,
  className,
}: {
  /** What is being chosen, for screen readers. */
  label: string;
  items: T[];
  value: string;
  onChange: (id: string) => void;
  /** The chosen item, on the closed control. */
  show: (item: T) => ReactNode;
  /** One item in the open list. */
  row: (item: T) => ReactNode;
  disabled?: boolean;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const chosen = items.find((item) => item.id === value) ?? items[0];

  useEffect(() => {
    if (!open) return;
    box.current?.querySelector<HTMLButtonElement>('[aria-selected="true"]')?.focus();
    const outside = (e: PointerEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    document.addEventListener('pointerdown', outside);
    return () => document.removeEventListener('pointerdown', outside);
  }, [open]);

  const keys = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') setOpen(false);
    const step = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0;
    if (!step || !open) return;
    e.preventDefault();
    const options = [...(box.current?.querySelectorAll<HTMLButtonElement>('[role="option"]') ?? [])];
    const at = options.indexOf(document.activeElement as HTMLButtonElement);
    options[(at + step + options.length) % options.length]?.focus();
  };

  return (
    <div ref={box} className={cn('relative', className)} onKeyDown={keys}>
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={label}
        disabled={disabled}
        onClick={() => setOpen(!open)}
        className={cn(
          'flex h-full w-full items-center justify-between gap-2 rounded-control border bg-surface px-2.5 py-2 text-left disabled:opacity-60',
          open ? 'border-accent-strong ring-2 ring-accent-soft' : 'border-line',
        )}
      >
        {show(chosen)}
        <Icon name="chevron" size={14} className={cn('text-muted', open && 'rotate-180')} />
      </button>
      {open && !disabled && (
        <ul
          role="listbox"
          aria-label={label}
          className="absolute top-full left-0 z-20 mt-1 w-max min-w-full rounded-card border border-line bg-surface p-1 shadow-float"
        >
          {items.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                role="option"
                aria-selected={item === chosen}
                onClick={() => {
                  onChange(item.id);
                  setOpen(false);
                }}
                className={cn(
                  'flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left',
                  item === chosen ? 'bg-accent-soft' : 'hover:bg-surface-soft',
                )}
              >
                {row(item)}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
