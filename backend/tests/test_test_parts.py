"""The locked test set can only be run one quarter at a time, with --final, and each quarter once."""
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "evaluate.py"


def run(*args, out):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), "--split", "test", "--out", str(out), *args],
                          capture_output=True, text=True)


def test_test_split_refuses_without_part_or_final(tmp_path):
    for args in ([], ["--final"], ["--part", "1"], ["--part", "1", "--final", "--limit", "5"]):
        r = run(*args, out=tmp_path)
        assert r.returncode != 0 and "Nothing was run" in r.stderr + r.stdout, args


def test_test_quarter_refuses_to_run_twice(tmp_path):
    (tmp_path / "results_test_part2.json").write_text("{}")
    r = run("--part", "2", "--final", out=tmp_path)
    assert r.returncode != 0 and "already ran" in r.stderr + r.stdout


def test_part_is_for_the_test_split_only(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--split", "val", "--part", "1", "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "test split only" in r.stderr + r.stdout


def test_live_calls_test_quarter_refuses_without_part_and_final(tmp_path):
    script = SCRIPT.with_name("run_live_calls.py")
    for args in (["--split", "test"], ["--split", "test", "--part", "1"], ["--split", "test", "--final"],
                 ["--split", "test", "--part", "1", "--final", "--n", "10"], ["--part", "1"], ["--final"]):
        r = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True)
        assert r.returncode != 0 and any(w in r.stderr + r.stdout for w in ("Nothing was run", "already ran", "test only")), args
