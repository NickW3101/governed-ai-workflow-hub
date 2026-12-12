
"""PII / NPI sanitizer: redact identifiers before text reaches any model.

Rules run in a fixed order so a card number is never half-eaten by the phone
rule. Card candidates must pass the Luhn checksum, which keeps loan numbers and
long IDs from being mislabeled. Names and street addresses are only caught when
you pass them (``extra_terms``) or when they match the street-address pattern,
so the result always reports what still needs a human read.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


def luhn_ok(digits: str) -> bool:
    d = [int(c) for c in digits if c.isdigit()]
    if not 13 <= len(d) <= 19:
        return False
    total = 0
    for i, n in enumerate(reversed(d)):
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


@dataclass
class Rule:
    name: str
    pattern: re.Pattern
    mask: str
    check: object = None  # optional callable(match_text) -> bool


RULES: list[Rule] = [
    Rule("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL]"),
    Rule("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN]"),
    Rule("ssn", re.compile(r"\b(?:SSN|social security(?: number)?)[:\s#]*(?:\d{3}[-\s]\d{2}[-\s]\d{4}|\d{9})\b", re.IGNORECASE), "[SSN]"),
    Rule("card", re.compile(r"\b(?:\d[ -]?){12,18}\d\b"), "[CARD]", luhn_ok),
    Rule("dob", re.compile(r"\b(?:DOB|date of birth)[:\s]*(?:\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b", re.IGNORECASE), "[DOB]"),
    # Keep the label words ("loan number is"); mask only the digits.
    Rule("loan_or_account", re.compile(
        r"\b(?P<keep>(?:loan|account|acct)(?:\s+(?:number|no\.?|#))?(?:\s+is)?[:\s#]*)\d{6,}\b", re.IGNORECASE),
        "[LOAN NUMBER]"),
    Rule("phone", re.compile(r"(?:\+1[ .-]?)?\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"), "[PHONE]"),
    Rule("street_address", re.compile(
        r"\b\d{2,6}\s+(?:[A-Z][a-z]+\s){1,3}(?:St|Street|Dr|Drive|Rd|Road|Ave|Avenue|Ln|Lane|Blvd|Ct|Court|Way|Trl|Trail|Pkwy|Cir)\b\.?"
        # A trailing "City ST 12345" belongs to the address, so it goes too.
        r"(?:,?\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?,?\s+[A-Z]{2}\s+\d{5}(?:-\d{4})?\b)?"),
        "[ADDRESS]"),
]


@dataclass
class SanitizeResult:
    text: str
    counts: dict = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    @property
    def needs_human_read(self) -> bool:
        """True unless caller-supplied names were actually redacted. Free-text
        names are never auto-detected, so any other match (an email, a card)
        does not make the text name-safe. Never assume clean."""
        return "name" not in self.counts


def sanitize(text: str, extra_terms: list[str] | None = None) -> SanitizeResult:
    counts: dict[str, int] = {}
    out = text
    for term in sorted(extra_terms or [], key=len, reverse=True):
        if not term.strip():
            continue
        pat = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
        out, n = pat.subn("[NAME]", out)
        if n:
            counts["name"] = counts.get("name", 0) + n
    for rule in RULES:
        def repl(m, rule=rule):
            if rule.check and not rule.check(m.group(0)):
                return m.group(0)
            counts[rule.name] = counts.get(rule.name, 0) + 1
            return (m.groupdict().get("keep") or "") + rule.mask
        out = rule.pattern.sub(repl, out)
    return SanitizeResult(out, counts)

