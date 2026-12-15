"""Save progress of a long run so a crash loses minutes, not hours. Writes are atomic."""
import json
import os
import sys
import traceback
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "results" / "ckpt"


def _die(kind, value, tb):
    """After a GPU error Python can hang instead of exiting (14 Dec, twice). Exit so the retry can resume."""
    traceback.print_exception(kind, value, tb)
    sys.stderr.flush()
    os._exit(1)


sys.excepthook = _die


def load(name, default):
    p = DIR / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(name, value):
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = DIR / f"{name}.tmp"
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(tmp, DIR / f"{name}.json")
