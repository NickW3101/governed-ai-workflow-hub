
# Source-of-truth gate

> **Evidence tier: SANITIZED SUMMARY** of a production governance rule. The governing facts document itself is private and is not published; `examples/facts.synthetic.json` shows the shape with an invented candidate. The executable version is `hub/sot_gate.py`.

## Rules
1. **One governing document.** Every factual claim (numbers, titles, scope words like "led", credentials) traces to a line in it. Working copies never override it.
2. **Read before you assert absence.** Before declaring a fact unverified or missing, pull the governing document in the same session, search the exact term, and cite the section or the search you ran.
3. **A memory summary is a pointer, not a source.** Summaries carry older conflicting versions.
4. **Corrections land the same day,** dated and numbered, and the corrected line is read back.
5. **On a conflict the governing document wins,** and the working copies are fixed in the same session.
6. **Build fresh.** Each document is built from the facts file plus the live posting, never by patching a prior document.
7. **Cite or drop.** An unsupported claim is removed or sourced, never waved through.

## How the code enforces it
| Rule | Check in `hub/sot_gate.py` |
|---|---|
| Numbers must be sourced | every normalized number ($11.2M = $11.2 million = $11,200,000) must appear in a fact |
| Scope cannot inflate | "led", "built", "managed"... need a fact that uses the same verb about the same work; otherwise the fix quotes the wording the source supports |
| Credentials are exact | credential language must name a listed credential |
| Stale figures are blocked | a dated correction turns its old value into an automatic FAIL with the replacement |
| Banned phrasing | a never-say list (for example, title inflation) fails with the approved alternative |

See `INCIDENT_DUAL_SOURCE_OF_TRUTH.md` for the failure that produced this gate.

