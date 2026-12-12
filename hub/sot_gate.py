
"""Source-of-truth gate.

Rule (see docs/protocols/GATE_RULES.md): one governing facts file. Every
substantive claim in a document must trace to a fact in that file. The gate
either cites the fact that supports each claim or returns the exact fix.
Cite-or-drop: an unsupported claim is never "probably fine".

Facts file (JSON)::

    {
      "subject": "Sam Whitaker (synthetic)",
      "facts": [{"id": "F-01", "text": "Sold 41 homes worth $11.2M in 2019."}],
      "credentials": ["MBA", "Certificate in Fictional Balloon Traffic Control"],
      "never_say": [{"phrase": "agent builder", "fix": "Say 'built and run a multi-assistant system'."}],
      "corrections": [{"id": "C-07", "date": "2024-09-15", "wrong": "89%", "right": "90%"}]
    }
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

from .claims import Claim, content_words, extract_claims, extract_numbers, scope_verbs


@dataclass
class Fact:
    id: str
    text: str

    @property
    def numbers(self):
        return {n.key() for n in extract_numbers(self.text)}

    @property
    def words(self):
        return content_words(self.text)


@dataclass
class FactBook:
    subject: str
    facts: list[Fact]
    credentials: list[str] = field(default_factory=list)
    never_say: list[dict] = field(default_factory=list)
    corrections: list[dict] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "FactBook":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    @classmethod
    def from_dict(cls, data: dict) -> "FactBook":
        ids = [f["id"] for f in data.get("facts", [])]
        if len(ids) != len(set(ids)):
            raise ValueError("fact ids must be unique")
        return cls(
            subject=data.get("subject", ""),
            facts=[Fact(f["id"], f["text"]) for f in data.get("facts", [])],
            credentials=list(data.get("credentials", [])),
            never_say=list(data.get("never_say", [])),
            corrections=list(data.get("corrections", [])),
        )


@dataclass
class Finding:
    line_no: int
    claim: str
    status: str  # "verified" | "fail"
    rule: str  # "number" | "scope" | "credential" | "never_say" | "correction" | "ok"
    detail: str
    fix: str = ""
    cites: list[str] = field(default_factory=list)


@dataclass
class GateResult:
    verdict: str  # "PASS" | "FAIL"
    findings: list[Finding]

    @property
    def failures(self) -> list[Finding]:
        return [f for f in self.findings if f.status == "fail"]

    def to_dict(self) -> dict:
        return {"verdict": self.verdict, "findings": [asdict(f) for f in self.findings]}

    def render(self) -> str:
        lines = [f"VERDICT: {self.verdict}  ({len(self.findings) - len(self.failures)} verified, {len(self.failures)} to fix)"]
        for f in self.findings:
            if f.status == "fail":
                lines.append(f"  FIX  line {f.line_no} [{f.rule}] {f.claim}")
                lines.append(f"       why: {f.detail}")
                lines.append(f"       fix: {f.fix}")
            else:
                lines.append(f"  OK   line {f.line_no} cites {', '.join(f.cites)}")
        return "\n".join(lines)


def _best_support(claim: Claim, facts: Iterable[Fact]) -> list[Fact]:
    """Facts ranked by keyword overlap with the claim (most overlap first)."""
    words = content_words(claim.text)
    scored = [(len(words & f.words), f) for f in facts]
    scored = [s for s in scored if s[0] > 0]
    scored.sort(key=lambda s: -s[0])
    return [f for _, f in scored]


def check_document(document: str, book: FactBook) -> GateResult:
    findings: list[Finding] = []
    for claim in extract_claims(document):
        findings.extend(_check_claim(claim, book))
    if not findings:
        return GateResult("NO CLAIMS", [Finding(0, "(entire document)", "fail", "no_claims",
                                                "The document contains no checkable claims, so there is nothing to verify.",
                                                "Add substantive claims that the source of truth can verify.")])
    verdict = "FAIL" if any(f.status == "fail" for f in findings) else "PASS"
    return GateResult(verdict, findings)


def _check_claim(claim: Claim, book: FactBook) -> list[Finding]:
    out: list[Finding] = []
    lower = claim.text.lower()

    for rule in book.never_say:
        if rule["phrase"].lower() in lower:
            out.append(Finding(claim.line_no, claim.text, "fail", "never_say",
                               f"'{rule['phrase']}' is on the never-say list.", rule.get("fix", "Remove it.")))

    corrected = set()
    for c in book.corrections:
        wrong = c["wrong"]
        if re.search(rf"(?<![\w.]){re.escape(wrong)}(?![\w])", claim.text):
            out.append(Finding(claim.line_no, claim.text, "fail", "correction",
                               f"Correction {c['id']} ({c.get('date', '')}) replaced '{wrong}' with '{c['right']}'.",
                               f"Change '{wrong}' to '{c['right']}'."))
            corrected.update(n.key() for n in extract_numbers(wrong))

    ranked = _best_support(claim, book.facts)
    cites: list[str] = []

    # Numbers: each one must appear in a fact, preferably the best-matching one.
    all_fact_numbers = {}
    for f in book.facts:
        for k in f.numbers:
            all_fact_numbers.setdefault(k, []).append(f)
    for n in claim.numbers:
        holders = all_fact_numbers.get(n.key(), [])
        if n.key() in corrected:
            continue
        if not holders:
            near = ranked[0].text if ranked else "no related fact"
            out.append(Finding(claim.line_no, claim.text, "fail", "number",
                               f"'{n.raw}' does not appear in the source of truth.",
                               f"Use the sourced figure or drop the number. Closest fact: \"{near}\""))
        else:
            pick = next((f for f in ranked if f in holders), holders[0])
            if len(content_words(claim.text) & pick.words) < 2:
                out.append(Finding(claim.line_no, claim.text, "fail", "number",
                                   f"'{n.raw}' appears in the source of truth only in an unrelated fact ({pick.id}).",
                                   "Use the figure in its sourced context, or drop the number."))
            else:
                cites.append(pick.id)

    # Scope verbs: "led", "built", ... need a fact that uses the same verb about the same thing.
    for verb in claim.verbs:
        support = [f for f in ranked if verb in scope_verbs(f.text) and len(content_words(claim.text) & f.words) >= 2]
        if support:
            cites.append(support[0].id)
        else:
            near = ranked[0] if ranked else None
            fix = (f"Use the wording the source supports: \"{near.text}\" ({near.id})" if near
                   else "Drop the line or add the fact to the source of truth first.")
            out.append(Finding(claim.line_no, claim.text, "fail", "scope",
                               f"Scope verb '{verb}' is not supported by any fact about this work.", fix))

    # Credentials: a credential-like phrase must name a listed credential.
    if claim.has_credential and not any(c.lower() in lower for c in book.credentials):
        out.append(Finding(claim.line_no, claim.text, "fail", "credential",
                           "Credential language does not match any listed credential.",
                           "Name the credential exactly as listed, or remove it. Listed: " + "; ".join(book.credentials)))

    if not out:
        if claim.has_credential:
            cites.append("credentials")
        if not cites and ranked and len(content_words(claim.text) & ranked[0].words) >= 2:
            cites = [ranked[0].id]
        cites = sorted(set(cites))
        if cites:
            out.append(Finding(claim.line_no, claim.text, "verified", "ok", "Supported.", cites=cites))
        else:
            out.append(Finding(claim.line_no, claim.text, "fail", "scope",
                               "No fact in the source of truth relates to this claim.",
                               "Drop the line or add the fact to the source of truth first."))
    return out

