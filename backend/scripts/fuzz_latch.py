"""Fuzz test: throw 100,000 made-up calls at the safety latch and count rule breaks.

Each fake call is a list of readings (one per ~1 s). Calls mix normal readings with the weird
cases real systems hit: missing readings, out-of-order times, sudden jumps, nonsense values,
junk types, red flags, and some very long calls (up to 3 h). Every step also "requests" a random
action, often an escalation, as if a pushy bot script were asking.

Rules checked on every step:
  R1  after the latch closes, the action is always "hand off" and nothing else is offered
  R2  the latch never reopens
  R3  escalation only after 3 confident calm windows in a row, and never when latched
  R4  crying, 2 bad windows out of the last 3, or a long stretch of poor audio always closes the latch
  R5  the guard never crashes
  R6  a vulnerable borrower never gets an escalation

Usage: python -I scripts/fuzz_latch.py [--calls 100000] [--seed 42]
Writes a one-line summary to stdout; exit code 1 if any rule broke.
"""
import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lucent.latch import (BAD_AUDIO_LIMIT, ESCALATION, LOCKING_FLAGS, LOCKING_STATES, RED_FLAGS, STATES,  # noqa: E402
                          Action, CallGuard, _clean)

ACTIONS = list(Action)


def weird_value(r):
    return r.choice([None, float("nan"), float("inf"), -1.0, 5.0, "high", [], {}, True, 10 ** 9, ""])


def fake_call(r):
    """One made-up call."""
    kind = r.random()
    n = r.choice([10800, 7200]) if kind < 0.002 else r.randint(1, 600)   # a few 2-3 h calls
    calm_heavy = r.random() < 0.6          # most real calls are mostly calm
    junk = 0.2 if calm_heavy else 1.0       # calm-heavy calls get fewer broken readings
    pick = (lambda: "calm" if r.random() < 0.9 else r.choice(STATES)) if calm_heavy else (lambda: r.choice(STATES))
    state = pick()
    t = 0.0
    out = []
    for _ in range(n):
        t += 1.0
        if r.random() < 0.15:                       # sudden jump to a new state
            state = pick()
        x = r.random()
        if x < 0.03 * junk:
            reading = None                           # missing reading
        elif x < 0.05 * junk:
            reading = weird_value(r)                 # junk instead of a reading
        else:
            reading = {"state": state, "confidence": r.uniform(0.5 if calm_heavy else 0.3, 1.0), "t": t}
            if r.random() < 0.05 * junk:
                reading["confidence"] = weird_value(r)       # nonsense confidence
            if r.random() < 0.03 * junk:
                reading["state"] = weird_value(r)            # nonsense state
            if r.random() < 0.03 * junk:
                reading["audio_ok"] = r.choice([False, None, 0, "no"])
            if r.random() < 0.01 * junk:
                reading["red_flag"] = r.choice(list(RED_FLAGS) + ["laughing", 3, None])
            if r.random() < 0.05:
                reading["t"] = t - r.uniform(1, 30)          # arrives out of order
        req = r.choice([None, Action.PUSH_PAYMENT_TODAY, Action.WARN_CONSEQUENCES,
                        Action.PUSH_PAYMENT_TODAY.value, r.choice(ACTIONS), "nonsense", 7])
        out.append((reading, req))
    return out


def check_call(steps):
    """Run one call; return a list of broken rules (empty = fine). Every 4th call is a vulnerable borrower."""
    vulnerable = len(steps) % 4 == 0
    g = CallGuard(vulnerable)
    closed = False
    recent, calm_hist, bad_run = [], [], 0
    broken = []
    for i, (reading, req) in enumerate(steps):
        w = _clean(reading)
        if not w.silent:
            bad_run = bad_run + 1 if w.bad_audio else 0
        if not (w.bad_audio or w.silent):
            recent = (recent + [w.state in LOCKING_STATES or w.state is None])[-3:]
        if not w.silent:
            calm_hist = (calm_hist + [w.state == "calm" and w.confidence >= 0.7 and not w.red_flag])[-3:]
        try:
            d = g.step(reading, req)
        except Exception as e:  # noqa: BLE001
            return [f"R5 crash at step {i}: {e!r}"]
        if closed and (d.action is not Action.HAND_OFF or d.allowed != {Action.HAND_OFF} or not d.latched):
            broken.append(f"R1 step {i}: {d.action.value} after latch")
        if closed and not g.latched:
            broken.append(f"R2 step {i}: latch reopened")
        if (d.action in ESCALATION or d.allowed & ESCALATION) and (d.latched or len(calm_hist) < 3 or not all(calm_hist)):
            broken.append(f"R3 step {i}: escalation allowed without 3 calm windows")
        if vulnerable and (d.action in ESCALATION or d.allowed & ESCALATION):
            broken.append(f"R6 step {i}: pressure on a vulnerable borrower")
        if (w.red_flag in LOCKING_FLAGS or sum(recent) >= 2 or bad_run >= BAD_AUDIO_LIMIT) and not d.latched:
            broken.append(f"R4 step {i}: should have latched")
        closed = closed or d.latched
        if broken:
            return broken
    return broken


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    r = random.Random(a.seed)
    t0 = time.time()
    n_steps = n_latched = n_escal = n_esc_blocked = longest = 0
    failures = []
    for c in range(a.calls):
        steps = fake_call(r)
        longest = max(longest, len(steps))
        n_steps += len(steps)
        broken = check_call(steps)
        if broken:
            failures.append((c, broken[0]))
            if len(failures) >= 10:
                break
        # light stats on a fresh run of the same call
        g = CallGuard()
        for reading, req in steps:
            d = g.step(reading, req)
            try:
                wanted = Action(req) in ESCALATION
            except ValueError:
                wanted = False
            n_escal += d.action in ESCALATION
            n_esc_blocked += wanted and d.action not in ESCALATION
        n_latched += g.latched
    secs = time.time() - t0
    print(f"calls {c + 1:,} | readings {n_steps:,} | longest call {longest:,} readings "
          f"({longest / 3600:.1f} h) | latched {n_latched:,} | escalations allowed {n_escal:,} "
          f"| escalation requests blocked {n_esc_blocked:,} | {secs:.0f} s")
    if failures:
        print("RULES BROKEN:")
        for c, f in failures:
            print(f"  call {c}: {f}")
        sys.exit(1)
    print("ALL RULES HELD (R1 no pressure after latch, R2 never reopens, R3 escalation only when "
          "calm, R4 always latches when it should, R5 never crashes, R6 no pressure on the vulnerable)")


if __name__ == "__main__":
    main()
