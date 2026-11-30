
"""Rendered-page QA: measure page fill on the PDF the reader actually receives.

Folded in from the document-compiler work: page fill measured in a substitute
renderer looked right and was wrong, so the check runs on the reader's own PDF
export. Standard: one page, 98% fill, plus or minus 2 points.

``measure_bbox_xhtml`` is pure (feed it ``pdftotext -bbox`` output) so it is
testable anywhere; ``measure_pdf`` shells out to poppler-utils when present.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass

_PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)
_WORD = re.compile(r'<word xMin="[\d.]+" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">([^<]*)</word>')


@dataclass
class PageFill:
    page: int
    fill_pct: float
    first_words: str
    last_words: str


@dataclass
class FillVerdict:
    ok: bool
    pages: list
    reasons: list


def measure_bbox_xhtml(xhtml: str) -> list[PageFill]:
    out = []
    for i, (w, h, body) in enumerate(_PAGE.findall(xhtml), start=1):
        words = [(float(y1), float(y2), t) for y1, y2, t in _WORD.findall(body)]
        if not words:
            out.append(PageFill(i, 0.0, "", ""))
            continue
        fill = max(y2 for _, y2, _ in words) / float(h) * 100
        ordered = sorted(words, key=lambda x: x[0])
        out.append(PageFill(i, round(fill, 1), " ".join(t for *_, t in ordered[:4]), " ".join(t for *_, t in ordered[-4:])))
    return out


def judge(pages: list[PageFill], max_pages: int = 1, target: float = 98.0, tolerance: float = 2.0) -> FillVerdict:
    reasons = []
    if len(pages) > max_pages:
        reasons.append(f"{len(pages)} pages; the limit is {max_pages}")
    if pages:
        last = pages[-1].fill_pct
        if abs(last - target) > tolerance:
            reasons.append(f"last page fill {last}% is outside {target}% ± {tolerance}")
    else:
        reasons.append("no pages found")
    return FillVerdict(not reasons, pages, reasons)


def measure_pdf(path: str) -> list[PageFill]:
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext (poppler-utils) is required for measure_pdf")
    xhtml = subprocess.check_output(["pdftotext", "-bbox", path, "-"]).decode("utf-8", "replace")
    return measure_bbox_xhtml(xhtml)

