
"""Claim extraction and number normalization.

A *claim* is any line of a document that asserts something checkable: a number,
a scope verb ("led", "built", "trained"), or a credential. Everything else
(headings, contact lines, blank lines) is skipped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SCOPE_VERBS = (
    "led", "lead", "built", "build", "managed", "manage", "founded", "created",
    "launched", "designed", "trained", "mentored", "owned", "grew", "doubled",
    "launch", "architected", "headed", "ran",
)

CREDENTIAL_HINTS = re.compile(
    r"\b(certified|certification|certificate|licen[cs]ed?|license|associate|"
    r"accredited|credential|MBA|CFA|PMP|CPA|level\s+[1-3I]+)\b",
    re.IGNORECASE,
)

# $11.2M  41  90%  1,000+  2019  4.5  $1.2 million  30k
_NUM = re.compile(
    r"(?<![\w.])(\$)?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(%|percent|[kKmMbB]\b|million|billion|thousand)?(\+)?"
)

_MULT = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}


@dataclass(frozen=True)
class Number:
    raw: str
    value: float
    unit: str  # "", "%", "$"

    def key(self) -> tuple[float, str]:
        return (round(self.value, 6), self.unit)


def extract_numbers(text: str) -> list[Number]:
    """Return every number in *text*, normalized so "$11.2M" == "$11.2 million" == "$11,200,000"."""
    out: list[Number] = []
    for m in _NUM.finditer(text):
        dollar, digits, suffix, _plus = m.groups()
        value = float(digits.replace(",", ""))
        unit = ""
        if suffix:
            s = suffix.lower()
            if s in ("%", "percent"):
                unit = "%"
            elif s in _MULT:
                value *= _MULT[s]
        if dollar:
            unit = "$"
        out.append(Number(raw=m.group(0).strip(), value=value, unit=unit))
    return out


_WORD = re.compile(r"[a-z][a-z'\-]+")
STOPWORDS = frozenset(
    "a an and are as at be by for from has have in into is it its of on or our "
    "over per than that the their this to was were with within across about after "
    "before more most new one two all any each every".split()
)


def content_words(text: str) -> set[str]:
    words = {w.strip("'-") for w in _WORD.findall(text.lower())}
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def scope_verbs(text: str) -> list[str]:
    lower = text.lower()
    return [v for v in SCOPE_VERBS if re.search(rf"\b{v}\b", lower)]


@dataclass
class Claim:
    line_no: int
    text: str
    numbers: list[Number] = field(default_factory=list)
    verbs: list[str] = field(default_factory=list)
    has_credential: bool = False


_SKIP = re.compile(r"^\s*(#|$|---|\|?\s*-{3,})")
_CONTACT = re.compile(r"@|https?://|\(\d{3}\)|\bphone\b|\bemail\b", re.IGNORECASE)


def extract_claims(document: str) -> list[Claim]:
    """Split a document into checkable claims, one per non-trivial line."""
    claims: list[Claim] = []
    for i, line in enumerate(document.splitlines(), start=1):
        if _SKIP.match(line) or _CONTACT.search(line):
            continue
        is_bullet = bool(re.match(r"^\s*[-*\u2022]\s+", line))
        text = re.sub(r"^\s*[-*\u2022]\s*", "", line).strip()
        if not text:
            continue
        nums = extract_numbers(text)
        verbs = scope_verbs(text)
        cred = bool(CREDENTIAL_HINTS.search(text))
        if is_bullet or nums or verbs or cred:
            claims.append(Claim(i, text, nums, verbs, cred))
    return claims

