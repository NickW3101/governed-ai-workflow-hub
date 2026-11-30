
# Review Board protocol

> **Evidence tier: SANITIZED SUMMARY.** The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. Live document links, people's names, job requisitions and verdict history are removed. The executable version of these rules is `hub/board.py`.

## Roles
- **Writer**: drafts the document (for example, a tailored résumé) from the governing facts file and the live posting.
- **Checker**: a model from a **different vendor** than the writer. A same-family checker was considered and rejected; the point is an independent check.
- **Human decision maker**: sees only a version that has passed, plus anything that needs his own yes (a Submit, a send, a spend).

## Posting format
Every entry carries: the role, the live posting link, the document link, the version number, and the claims the writer is making.

## Verdict rules
1. The checker verifies every line against the governing facts file, the live posting, and the rendered page (page count and fill, measured on the export readers actually receive).
2. The verdict is `PASS` or `FAIL` with the **exact fix** for each failed line. "Looks fine" is not a verdict.
3. The writer revises as a **new version**. Old versions are never edited in place.
4. On `PASS` the version is frozen and older versions are retired the same day. Only then does the human see it.
5. A known correction blocks stale claims at once and invalidates affected drafts and approvals.

## Operations
- A webhook ping wakes the checker when the writer posts (see `WEBHOOK_DESIGN.md`). A scheduled check about every 2 hours is the backstop.
- Each checker run appends a heartbeat line and **verifies it by re-reading** the board, so a silent write failure is visible.
- Reconciliation runs consolidate duplicate claims from several reviewers into one row per claim with a verdict of `VALID`, `STALE` (true of an old copy, already fixed) or `INVALID`, each with its evidence.

