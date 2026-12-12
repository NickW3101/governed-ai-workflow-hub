
"""Command line: python -m hub <command>

  gate      --facts FILE --doc FILE [--json]     Run the source-of-truth gate on a document
  demo                                         Full writer -> checker -> revise -> PASS loop on synthetic data
  sanitize  [FILE] [--name NAME ...]            Redact PII/NPI (reads stdin when FILE is omitted)
  score     --impact N --reach N --data N --effort N --risk N
  remind    --who WHO --action ACTION --books FILE
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import board, coordination, sanitizer, sot_gate, usecase

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _demo() -> int:
    facts = sot_gate.FactBook.load(EXAMPLES / "facts.synthetic.json")
    writer = board.Participant("Writer bot", "vendor-a")
    checker = board.Participant("Checker bot", "vendor-b")
    with tempfile.TemporaryDirectory() as tmp:
        b = board.ReviewBoard(Path(tmp) / "board.jsonl", facts)
        b.post("E-001", "Sales Manager (synthetic posting)", "https://jobs.example.com/req/1001", writer,
               (EXAMPLES / "draft_v1.md").read_text())
        print("== v1 posted by", writer.name, f"({writer.vendor})")
        try:
            b.check("E-001", board.Participant("Same-vendor bot", "vendor-a"))
        except board.VendorConflict as e:
            print("== same-vendor checker rejected:", e)
        r1 = b.check("E-001", checker)
        print(r1.render())
        try:
            b.release("E-001")
        except board.BoardError as e:
            print("== release blocked:", e)
        b.revise("E-001", writer, (EXAMPLES / "draft_v2.md").read_text())
        print("== v2 posted")
        r2 = b.check("E-001", checker)
        print(r2.render())
        print("== heartbeat verified by re-read:", b.heartbeat(checker))
        b.release("E-001")
        print("== released to human, version", b.entries["E-001"].current.number)
        print("== audit log events:", ", ".join(e["type"] for e in b.events()))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m hub", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate"); g.add_argument("--facts", required=True); g.add_argument("--doc", required=True); g.add_argument("--json", action="store_true")
    sub.add_parser("demo")
    s = sub.add_parser("sanitize"); s.add_argument("file", nargs="?"); s.add_argument("--name", action="append", default=[])
    sc = sub.add_parser("score")
    for f in ("impact", "reach", "data", "effort", "risk"):
        sc.add_argument(f"--{f}", type=int, required=True)
    r = sub.add_parser("remind"); r.add_argument("--who", required=True); r.add_argument("--action", required=True); r.add_argument("--books", required=True)
    a = p.parse_args(argv)

    if a.cmd == "gate":
        res = sot_gate.check_document(Path(a.doc).read_text(encoding="utf-8"), sot_gate.FactBook.load(a.facts))
        print(json.dumps(res.to_dict(), indent=2) if a.json else res.render())
        return 0 if res.verdict == "PASS" else 1
    if a.cmd == "demo":
        return _demo()
    if a.cmd == "sanitize":
        text = Path(a.file).read_text(encoding="utf-8") if a.file else sys.stdin.read()
        res = sanitizer.sanitize(text, a.name)
        print(res.text)
        print(f"\n# redacted: {json.dumps(res.counts)}" + ("  (nothing matched: a human still reads it for names)" if res.needs_human_read else ""), file=sys.stderr)
        return 0
    if a.cmd == "score":
        s_ = usecase.score_use_case(a.impact, a.reach, a.data, a.effort, a.risk)
        print(f"{s_.score}/100  {s_.verdict}: {s_.why}")
        return 0
    if a.cmd == "remind":
        books = json.loads(Path(a.books).read_text(encoding="utf-8"))
        d = coordination.decide(a.who, a.action, tasks=books.get("tasks"), calendar=books.get("calendar"), sent_mail=books.get("sent_mail"))
        print(f"{d.action.upper()}: {d.reason}")
        for e in d.evidence:
            print(f"  - {e.source}: {e.item} ({e.state})")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

