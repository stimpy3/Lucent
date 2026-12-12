import { Button } from '@/components/ui/Button/Button';

/** The third chat. The call itself is task 11 (tasks/todo.md). */
export function LiveCall() {
  return (
    <section className="grid place-items-center rounded-card border border-line bg-surface p-6">
      <div className="flex max-w-sm flex-col items-center gap-3 text-center">
        <h1 className="text-lg font-extrabold">Live call</h1>
        <p className="text-xs text-muted">
          Ava talks, you answer. How you sound changes her tone, or hands the call to a person.
        </p>
        <Button disabled className="disabled:opacity-40">
          Start talking live
        </Button>
        <p className="text-2xs text-muted">Not connected yet. Use Talk and Dev for now.</p>
      </div>
    </section>
  );
}
