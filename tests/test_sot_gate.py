
import json
from pathlib import Path

import pytest

from hub.sot_gate import FactBook, check_document

EX = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def book():
    return FactBook.load(EX / "facts.synthetic.json")


def test_v1_fails_with_one_fix_per_problem(book):
    res = check_document((EX / "draft_v1.md").read_text(), book)
    assert res.verdict == "FAIL"
    rules = sorted(f.rule for f in res.failures)
    assert rules == ["correction", "credential", "never_say", "never_say", "scope"]


def test_v2_passes_and_every_claim_cites_a_fact(book):
    res = check_document((EX / "draft_v2.md").read_text(), book)
    assert res.verdict == "PASS"
    assert all(f.cites for f in res.findings)


def test_unsourced_number_gets_closest_fact_in_fix(book):
    res = check_document("- Top 10 division producer in 9 years.", book)
    (f,) = res.failures
    assert f.rule == "number" and "F-02" not in f.cites and "3 years" in f.fix


def test_scope_inflation_is_caught(book):
    res = check_document("- Led the rebuild of the listing syndication feed.", book)
    assert res.failures[0].rule == "scope"
    assert "Partnered with developers" in res.failures[0].fix


def test_unrelated_claim_is_dropped_not_guessed(book):
    res = check_document("- Speaks fluent Portuguese.", book)
    assert res.verdict == "FAIL" and res.failures[0].rule == "scope"


def test_correction_wins_over_stale_figure(book):
    res = check_document("- Customer satisfaction of 89% across sales roles.", book)
    assert [f.rule for f in res.failures] == ["correction"]
    assert "90%" in res.failures[0].fix


def test_duplicate_fact_ids_are_rejected():
    with pytest.raises(ValueError):
        FactBook.from_dict({"facts": [{"id": "F-1", "text": "a"}, {"id": "F-1", "text": "b"}]})


def test_result_serializes_to_json(book):
    res = check_document((EX / "draft_v1.md").read_text(), book)
    data = json.loads(json.dumps(res.to_dict()))
    assert data["verdict"] == "FAIL" and len(data["findings"]) >= 6



def test_empty_document_is_no_claims_not_a_pass(book):
    res = check_document("", book)
    assert res.verdict == "NO CLAIMS"
    assert res.failures and res.failures[0].rule == "no_claims"


def test_headings_only_document_is_no_claims(book):
    res = check_document("# Sam Whitaker (synthetic)\n\n## Experience\n", book)
    assert res.verdict == "NO CLAIMS"


def test_single_word_overlap_does_not_verify_a_claim(book):
    res = check_document("- Fired for embezzling homebuilder funds in 2019.\n", book)
    assert res.verdict == "FAIL"
