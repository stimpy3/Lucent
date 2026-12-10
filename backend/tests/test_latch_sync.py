"""The two copies of the safety latch must decide alike: lucent/latch.py (live calls) and
frontend/src/lib/guard.ts (the desk's scripted calls). Both get the same readings, hand-written and
random; any difference in action, lock, reason or allowed actions fails. Needs Node 22.18+ on PATH.
A change to either latch has to be made in the other."""
import json
import random
import shutil
import subprocess
from pathlib import Path

from lucent.latch import RED_FLAGS, STATES, Action, CallGuard

RUNNER = Path(__file__).resolve().parents[2] / "frontend" / "scripts" / "run-guard.mjs"
PUSH = Action.PUSH_PAYMENT_TODAY.value
calm = {"state": "calm", "confidence": 0.9}
distressed = {"state": "distressed", "confidence": 0.9}
resigned = {"state": "resigned", "confidence": 0.9}
bad_audio = {"state": None, "audio_ok": False}
silence = {"state": None, "red_flag": "no_response"}

FIXED = [
    [calm] * 5,
    [calm, distressed, calm, distressed, calm],
    [calm] * 3 + [resigned] * 6 + [calm] * 4,
    [calm] * 3 + [{**calm, "red_flag": "sudden_calm"}] * 4 + [calm] * 4,
    [calm] * 3 + [silence] * 6 + [calm] * 4,
    [calm, {**calm, "red_flag": "crying"}, calm],
    [calm] * 3 + [bad_audio] * 9 + [calm] * 4,
    [calm] + [bad_audio] * 10 + [calm],
    [bad_audio] * 6 + [silence] * 3 + [bad_audio] * 6,
    [distressed, bad_audio, silence, distressed],
    [None, None], ["junk", 7], [[], []], [{}, {}],
    [{"state": "calm", "confidence": 0.4}] * 2,
    [{"state": "calm", "confidence": True}] * 2,
    [{**calm, "audio_ok": None}] * 2,
    [{**calm, "audio_ok": "no"}] * 2,
]


def random_reading(r):
    if r.random() < 0.06:
        return r.choice([None, "junk", 3, [], {}, {"confidence": 0.9}])
    if r.random() < 0.15:
        return dict(bad_audio)
    if r.random() < 0.08:
        return dict(silence)
    reading = {"state": r.choice(("calm",) * 8 + STATES + ("happy",)),
               "confidence": r.choice([r.uniform(0.5, 1), 0.9, 0.7, 0.5, 0.49, 1.2, -1, "high", None])
               if r.random() < 0.3 else 0.9}
    if r.random() < 0.08:
        reading["red_flag"] = r.choice(RED_FLAGS + ("laughing", 3, None))
    if r.random() < 0.04:
        reading["audio_ok"] = r.choice([True, False, None, 0, "no"])
    return reading


def random_calls(n=1500, seed=42):
    r = random.Random(seed)
    requests = [None, PUSH, PUSH, "warn about consequences", "hand off to a human", "continue", "nonsense", 7]
    calls = []
    for _ in range(n):
        steps = []
        while len(steps) < r.randint(1, 60):
            reading, run = random_reading(r), r.choice([1, 1, 1, 2, 4, 12])      # runs, to reach the limits
            for _ in range(run):
                steps.append((reading, r.choice(requests) if r.random() < 0.99 else "hand off to a human"))
        calls.append({"vulnerable": r.random() < 0.2, "steps": steps})
    return calls


def python_decisions(call):
    guard = CallGuard(call["vulnerable"])
    out = []
    for reading, requested in call["steps"]:
        d = guard.step(reading, requested)
        out.append([d.action.value, d.latched, d.reason, sorted(a.value for a in d.allowed)])
    return out


def test_the_desk_latch_decides_as_the_backend_latch_does():
    node = shutil.which("node")
    assert node, "Node is needed to check the two latches against each other"
    calls = [{"vulnerable": v, "steps": [(reading, PUSH) for reading in s]} for s in FIXED for v in (False, True)]
    calls += random_calls()
    run = subprocess.run([node, str(RUNNER)], input=json.dumps(calls), capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr
    for call, theirs in zip(calls, json.loads(run.stdout), strict=True):
        for i, (ours, desk) in enumerate(zip(python_decisions(call), theirs, strict=True)):
            assert ours == desk, f"step {i} of {call['steps'][:i + 1]} (vulnerable={call['vulnerable']})"
