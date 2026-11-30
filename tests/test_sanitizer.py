
from pathlib import Path

from hub.sanitizer import luhn_ok, sanitize

EX = Path(__file__).resolve().parent.parent / "examples"


def test_sample_is_fully_redacted():
    res = sanitize((EX / "sanitizer_sample.txt").read_text(), extra_terms=["Maria Alvarez", "Alvarez"])
    for leaked in ("maria.alvarez88", "123-45-6789", "4111 1111 1111 1111", "555-0142", "8841207391",
                   "1200 Sample Creek Dr", "03/14/1985", "Alvarez"):
        assert leaked not in res.text
    assert res.counts == {"name": 2, "email": 1, "ssn": 1, "card": 1, "dob": 1,
                          "loan_or_account": 1, "phone": 1, "street_address": 1}


def test_luhn_rejects_non_card_digit_runs():
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")
    res = sanitize("Reference 1234 5678 9012 3456 is not a card.")
    assert "card" not in res.counts


def test_clean_text_still_flags_human_read():
    res = sanitize("Please summarize next steps for the buyers.")
    assert res.total == 0 and res.needs_human_read



def test_loan_label_words_survive_redaction():
    res = sanitize("and the loan number is 8841207391.")
    assert res.text == "and the loan number is [LOAN NUMBER]."


def test_city_state_zip_after_street_is_redacted():
    res = sanitize("Property: 1200 Sample Creek Dr, Denton TX 76210. Call me.")
    assert res.text == "Property: [ADDRESS]. Call me."
    assert "76210" not in res.text and "Denton" not in res.text
