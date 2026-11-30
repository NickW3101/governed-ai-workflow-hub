
"""The browser demo and the Python package must reach the same verdicts.

Runs docs/assets/hub.js under Node (skipped when Node is not installed).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hub.sanitizer import sanitize
from hub.sot_gate import FactBook, check_document
from hub.usecase import score_use_case

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")


def js(expr: str):
    script = f"const Hub = require({json.dumps(str(ROOT / 'docs/assets/hub.js'))}); const fs = require('fs');\n" \
             f"process.stdout.write(JSON.stringify({expr}));"
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@pytest.mark.parametrize("draft", ["draft_v1.md", "draft_v2.md"])
def test_gate_parity(draft):
    facts_path, doc_path = EX / "facts.synthetic.json", EX / draft
    py = check_document(doc_path.read_text(), FactBook.load(facts_path)).to_dict()
    j = js(f"Hub.checkDocument(fs.readFileSync({json.dumps(str(doc_path))}, 'utf8'), "
           f"JSON.parse(fs.readFileSync({json.dumps(str(facts_path))}, 'utf8')))")
    assert j["verdict"] == py["verdict"]
    assert [(f["line"], f["rule"], f["cites"]) for f in j["findings"]] == \
           [(f["line_no"], f["rule"], f["cites"]) for f in py["findings"]]


def test_sanitizer_parity():
    sample = (EX / "sanitizer_sample.txt").read_text()
    names = ["Maria Alvarez", "Alvarez"]
    j = js(f"Hub.sanitize(fs.readFileSync({json.dumps(str(EX / 'sanitizer_sample.txt'))}, 'utf8'), {json.dumps(names)})")
    py = sanitize(sample, names)
    assert j["text"] == py.text and j["counts"] == py.counts


def test_scorer_parity():
    for v in [(5, 4, 4, 2, 2), (5, 5, 5, 1, 5), (5, 5, 2, 1, 1), (3, 3, 3, 3, 3), (1, 1, 3, 5, 4)]:
        keys = dict(zip(["impact", "reach", "data", "effort", "risk"], v))
        j = js(f"Hub.scoreUseCase({json.dumps(keys)})")
        py = score_use_case(*v)
        assert (j["score"], j["verdict"]) == (py.score, py.verdict)

