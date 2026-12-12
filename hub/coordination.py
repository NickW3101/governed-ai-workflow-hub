
"""Check-before-remind and check-before-create for several assistants sharing one set of books.

Before any assistant reminds the human, it searches the shared task list (open
and completed), the shared calendar and sent mail for the same person or
company *and* the same action. Handled items are closed, not re-asked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TITLE = re.compile(r"^(?P<action>.+?) - (?P<who>.+?) \[created by (?P<creator>[^\]]+)\]$")


def title(action: str, who: str, creator: str) -> str:
    """Canonical title format: 'Action - Person or Company [created by Assistant]'."""
    return f"{action.strip()} - {who.strip()} [created by {creator.strip()}]"


def _norm(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2}


@dataclass
class Evidence:
    source: str  # tasks | calendar | sent_mail
    item: str
    state: str  # open | completed | sent | scheduled


@dataclass
class Decision:
    action: str  # remind | close | already_scheduled | inconclusive
    reason: str
    evidence: list[Evidence] = field(default_factory=list)


def _match(who: str, action: str, text: str) -> bool:
    """Match only when every word of the person AND every word of the action
    appears in the text. A single shared word ("send", "Acme") is not a match:
    it closed reminders nobody had handled."""
    t = _norm(text)
    w, a = _norm(who), _norm(action)
    return bool(w) and bool(a) and w <= t and a <= t


def decide(who: str, action: str, *, tasks: list[dict] | None, calendar: list[dict] | None,
           sent_mail: list[dict] | None) -> Decision:
    """Decide whether a reminder about (who, action) should reach the human.

    Pass ``None`` for any shared place the assistant could not read; the
    decision is then 'inconclusive' instead of a reminder from memory alone.
    """
    unreadable = [n for n, v in (("tasks", tasks), ("calendar", calendar), ("sent_mail", sent_mail)) if v is None]
    ev: list[Evidence] = []
    for t in tasks or []:
        if _match(who, action, t["title"] + " " + t.get("notes", "")):
            ev.append(Evidence("tasks", t["title"], "completed" if t.get("completed") else "open"))
    for c in calendar or []:
        if _match(who, action, c["title"]):
            ev.append(Evidence("calendar", c["title"], "scheduled"))
    for m in sent_mail or []:
        if _match(who, action, m.get("to", "") + " " + m["subject"] + " " + m.get("body", "")):
            ev.append(Evidence("sent_mail", m["subject"], "sent"))

    if any(e.state in ("completed", "sent") for e in ev):
        return Decision("close", "Already handled; close the item instead of re-asking.", ev)
    if any(e.state == "scheduled" for e in ev):
        return Decision("already_scheduled", "A matching calendar item exists; do not duplicate it.", ev)
    if unreadable:
        return Decision("inconclusive", "Could not read: " + ", ".join(unreadable) + ". Say so plainly; do not remind from memory.", ev)
    if any(e.state == "open" for e in ev):
        return Decision("remind", "Open task found and nothing shows it handled.", ev)
    return Decision("remind", "No record anywhere; create the task with the canonical title, then remind.", ev)


def find_duplicate(new_title: str, tasks: list[dict]) -> dict | None:
    """Check-before-create: return the existing task that matches the same action and person."""
    m = TITLE.match(new_title)
    if not m:
        raise ValueError("title must follow 'Action - Person [created by Assistant]'")
    for t in tasks:
        tm = TITLE.match(t["title"])
        if tm and _norm(tm["action"]) == _norm(m["action"]) and _norm(tm["who"]) == _norm(m["who"]):
            return t
    return None

