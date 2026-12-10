// Runs the desk's latch (src/lib/guard.ts) on readings given as JSON on stdin, for
// backend/tests/test_latch_sync.py. Needs Node 22.18 or newer, which reads TypeScript directly.
import { text } from 'node:stream/consumers';
import { newGuard, stepGuard } from '../src/lib/guard.ts';

const calls = JSON.parse(await text(process.stdin));
const decisions = calls.map(({ vulnerable, steps }) => {
  let guard = newGuard(vulnerable);
  return steps.map(([reading, requested]) => {
    const result = stepGuard(guard, reading, requested ?? undefined);
    guard = result.guard;
    const { action, latched, reason, allowed } = result.decision;
    return [action, latched, reason, [...allowed].sort()];
  });
});
process.stdout.write(JSON.stringify(decisions));
