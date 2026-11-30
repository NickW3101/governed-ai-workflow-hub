
from hub.claims import extract_claims, extract_numbers


def keys(text):
    return [n.key() for n in extract_numbers(text)]


def test_dollar_suffix_forms_normalize_to_same_value():
    assert keys("$11.2M") == keys("$11.2 million") == keys("$11,200,000")


def test_percent_and_plain_numbers_are_distinct():
    assert keys("90%") != keys("90")
    assert keys("90 percent") == keys("90%")


def test_plus_suffix_is_ignored_for_value():
    assert keys("1,000+") == keys("1000")


def test_headings_and_contact_lines_are_not_claims():
    doc = "# Name\njane@example.com | (555) 010-0100\n\n- Sold 12 homes.\nA plain sentence."
    claims = extract_claims(doc)
    assert [c.line_no for c in claims] == [4]


def test_scope_verbs_and_credentials_are_detected():
    (c,) = extract_claims("Led a team and earned a PMP certification.")
    assert "led" in c.verbs and c.has_credential

