
"""Writer/checker review board.

One vendor's model writes, a *different* vendor's model checks. The writer
posts the role, the live posting link, the document version and the text. The
checker runs the source-of-truth gate and writes PASS or the exact fixes. The
writer revises as a new version until PASS. Only a PASSed version is frozen and
released to the human.

State is an append-only JSON Lines log, so every verdict, revision and
heartbeat is auditable and the board can be rebuilt by replaying the file.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .sot_gate import FactBook, GateResult, check_document


class BoardError(Exception):
    """A protocol rule was broken."""


class VendorConflict(BoardError):
    """Writer and checker come from the same vendor (rejected by design)."""


@dataclass(frozen=True)
class Participant:
    name: str
    vendor: str


@dataclass
class Version:
    number: int
    text: str
    verdict: str = "PENDING"  # PENDING | PASS | FAIL
    fixes: tuple = ()


@dataclass
class Entry:
    entry_id: str
    role: str
    posting_url: str
    writer: Participant
    versions: list
    frozen: bool = False

    @property
    def current(self) -> Version:
        return self.versions[-1]


class ReviewBoard:
    def __init__(self, log_path: str | Path, facts: FactBook, clock=time.time):
        self.log_path = Path(log_path)
        self.facts = facts
        self.clock = clock
        self.entries: dict[str, Entry] = {}
        if self.log_path.exists():
            self._replay()

    # ---- log -----------------------------------------------------------
    def _append(self, event: dict) -> None:
        event = {"ts": self.clock(), **event}
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True) + "\n")

    def events(self) -> list[dict]:
        if not self.log_path.exists():
            return []
        return [json.loads(l) for l in self.log_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def _replay(self) -> None:
        for e in self.events():
            kind = e["type"]
            if kind == "post":
                w = Participant(**e["writer"])
                self.entries[e["entry_id"]] = Entry(e["entry_id"], e["role"], e["posting_url"], w,
                                                    [Version(1, e["text"])])
            elif kind == "verdict":
                v = self.entries[e["entry_id"]].current
                v.verdict, v.fixes = e["verdict"], tuple(e["fixes"])
            elif kind == "revise":
                ent = self.entries[e["entry_id"]]
                ent.versions.append(Version(e["version"], e["text"]))
            elif kind == "freeze":
                self.entries[e["entry_id"]].frozen = True

    # ---- protocol ------------------------------------------------------
    def post(self, entry_id: str, role: str, posting_url: str, writer: Participant, text: str) -> Entry:
        if entry_id in self.entries:
            raise BoardError(f"entry {entry_id} already exists; revise it instead")
        if not posting_url.startswith(("http://", "https://")):
            raise BoardError("a live posting link is required before review")
        entry = Entry(entry_id, role, posting_url, writer, [Version(1, text)])
        self.entries[entry_id] = entry
        self._append({"type": "post", "entry_id": entry_id, "role": role, "posting_url": posting_url,
                      "writer": asdict(writer), "version": 1, "text": text})
        return entry

    def check(self, entry_id: str, checker: Participant) -> GateResult:
        entry = self._get(entry_id)
        if checker.vendor.lower() == entry.writer.vendor.lower():
            raise VendorConflict(
                f"checker {checker.name} and writer {entry.writer.name} share vendor '{checker.vendor}'; "
                "an independent check needs a different vendor")
        if entry.current.verdict != "PENDING":
            raise BoardError(f"version {entry.current.number} already has a verdict; post a revision")
        result = check_document(entry.current.text, self.facts)
        fixes = tuple(f"line {f.line_no}: {f.fix}" for f in result.failures)
        entry.current.verdict, entry.current.fixes = result.verdict, fixes
        self._append({"type": "verdict", "entry_id": entry_id, "version": entry.current.number,
                      "checker": asdict(checker), "verdict": result.verdict, "fixes": list(fixes)})
        if result.verdict == "PASS":
            entry.frozen = True
            self._append({"type": "freeze", "entry_id": entry_id, "version": entry.current.number})
        return result

    def revise(self, entry_id: str, writer: Participant, text: str) -> Version:
        entry = self._get(entry_id)
        if writer != entry.writer:
            raise BoardError("only the original writer revises an entry")
        if entry.frozen:
            raise BoardError("entry is frozen after PASS; start a new entry for new work")
        if entry.current.verdict != "FAIL":
            raise BoardError("revise only after a FAIL verdict")
        v = Version(entry.current.number + 1, text)
        entry.versions.append(v)
        self._append({"type": "revise", "entry_id": entry_id, "version": v.number, "text": text})
        return v

    def release(self, entry_id: str) -> str:
        """Return the frozen final for the human. Refuses anything that has not PASSed."""
        entry = self._get(entry_id)
        if not entry.frozen or entry.current.verdict != "PASS":
            raise BoardError("nothing reaches the human before a PASS verdict")
        return entry.current.text

    def heartbeat(self, agent: Participant, note: str = "check ran") -> bool:
        """Append a heartbeat, then prove it landed by re-reading the log."""
        marker = f"{agent.name}:{self.clock()}:{note}"
        self._append({"type": "heartbeat", "agent": asdict(agent), "marker": marker})
        return any(e.get("marker") == marker for e in self.events())

    def _get(self, entry_id: str) -> Entry:
        try:
            return self.entries[entry_id]
        except KeyError:
            raise BoardError(f"no entry {entry_id}") from None

