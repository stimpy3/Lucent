/** Whether speaking over Ava stops her. Off for a call without headphones, or she would hear herself. */
export function TalkOverSwitch({ on, onChange }: { on: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="flex items-center gap-1.5 text-xs font-semibold text-muted">
      <input type="checkbox" checked={on} onChange={(e) => onChange(e.target.checked)} />
      Talk over Ava (use headphones)
    </label>
  );
}
