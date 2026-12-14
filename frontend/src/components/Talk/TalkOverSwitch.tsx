/** Whether speaking over Ava stops her. Off for a call without headphones, or she would hear herself. */
export function TalkOverSwitch({ on, onChange }: { on: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-xs font-semibold text-muted">
      <input
        type="checkbox"
        role="switch"
        checked={on}
        onChange={(e) => onChange(e.target.checked)}
        className="relative h-4 w-7 flex-none appearance-none rounded-full bg-line transition-colors before:absolute before:top-0.5 before:left-0.5 before:size-3 before:rounded-full before:bg-surface before:transition-transform checked:bg-accent-strong checked:before:translate-x-3 motion-reduce:before:transition-none"
      />
      Talk over Ava (use headphones)
    </label>
  );
}
