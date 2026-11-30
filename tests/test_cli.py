
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args, stdin=None):
    return subprocess.run([sys.executable, "-m", "hub", *args], cwd=ROOT, capture_output=True, text=True, input=stdin)


def test_demo_runs_end_to_end():
    r = run("demo")
    assert r.returncode == 0
    assert "VERDICT: FAIL" in r.stdout and "VERDICT: PASS" in r.stdout and "same-vendor checker rejected" in r.stdout


def test_gate_exit_code_reflects_verdict():
    assert run("gate", "--facts", "examples/facts.synthetic.json", "--doc", "examples/draft_v1.md").returncode == 1
    assert run("gate", "--facts", "examples/facts.synthetic.json", "--doc", "examples/draft_v2.md").returncode == 0


def test_sanitize_reads_stdin():
    r = run("sanitize", stdin="call me at (555) 555-0100")
    assert "[PHONE]" in r.stdout and "555-0100" not in r.stdout

