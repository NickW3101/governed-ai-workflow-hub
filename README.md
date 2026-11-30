
# Governed AI Workflow Hub

**The controls that make AI output safe to ship: a source-of-truth gate, a cross-vendor writer/checker review board, a PII sanitizer, a credential-safe webhook, and the coordination rules that let several AI assistants share one set of books.**

[**▶ Live demo**](https://nickw3101.github.io/governed-ai-workflow-hub/) (runs in your browser, synthetic data) · `python -m hub demo` (no install, standard library only) · 56 tests

---

## The problem

AI output fails quietly. A model writes a confident claim that was never true. Two assistants work from two documents that each claim to be the source of truth. A credential ends up in a log. A page that "measured 95% full" is 77% full in the reader's renderer. None of these is hypothetical. Each one happened in a live multi-assistant operation, was caught, and turned into a rule. This repository is those rules as running code.

## What I built

I run a multi-assistant AI system with a shared source-of-truth file, task tracking, and verification rules. The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. Passes and fails from that window are on record. The controls below are what anyone can run, test, and adopt:

| Control | What it enforces | Code |
|---|---|---|
| **Source-of-truth gate** | Every claim cites a fact in one governing file or gets the exact fix. Numbers are normalized ($11.2M = $11.2 million), scope words like "led" can't inflate, credentials must match exactly, and dated corrections block stale figures. | `hub/sot_gate.py` |
| **Review Board** | One vendor writes, a *different* vendor checks (same-vendor checks are rejected). Revisions are new versions. Nothing reaches the human before PASS. Append-only audit log, replayable, with heartbeats verified by re-reading. | `hub/board.py` |
| **PII/NPI sanitizer** | Redacts emails, SSNs, Luhn-valid cards, dates of birth, loan numbers, phones, street addresses and named people *before* text reaches a model. It never calls a no-match "clean." | `hub/sanitizer.py` |
| **Credential-safe webhook** | Wakes the checker the moment work lands. The host allow-list is checked before the secret is read, redirects are refused, the secret never reaches logs, and it retries once and then falls back. | `hub/webhook.py` |
| **Coordination rules** | Check before you remind, check before you create, close in the same turn, and report "inconclusive" instead of reminding from memory. | `hub/coordination.py` |
| **Rendered-page QA** | Measures page fill on the reader's own PDF, against one page at 98% ±2. | `hub/pagefill.py` |
| **Use-case scorer + ROI** | Decides which AI workflow gets piloted first, with hard caps for risk and data readiness, plus a defensible time-saved ROI model. | `hub/usecase.py` |

## How this was built

I wrote the rules, specs, and acceptance tests, and directed Claude Code to implement them.

## The business result

- **Wrong claims stop before a human sees them.** The checker returns a line-by-line fix list, the writer revises, and only a PASSed version is released. In production this loop produced passes *and* fails, and both are on record.
- **One book, not two.** The gate came out of a real incident in which the checker and writer were verifying against different "sources of truth" ([incident write-up](docs/protocols/INCIDENT_DUAL_SOURCE_OF_TRUTH.md)). Now every verdict cites its fact, so a wrong book shows up immediately.
- **Fewer pointless reminders.** Assistants close handled items instead of re-asking the human about them.
- **Adoption is decided, not guessed.** The scorer and ROI model turn "should we pilot this?" into a number with stated assumptions.

## Architecture

```mermaid
flowchart LR
    subgraph Inputs
      P[Source request] --> W
      F[(Governing facts file<br/>one source of truth)]
    end
    W[Writer model<br/>vendor A] -->|post v1, v2...| B[Review Board<br/>append-only log]
    B -->|webhook ping<br/>allow-listed, no redirects| C[Checker model<br/>vendor B]
    S[PII sanitizer] -.->|redact before any model call| W
    S -.-> C
    C -->|run gate| G{Source-of-truth gate}
    F --> G
    G -->|FAIL + exact fixes| B
    G -->|PASS: cite every fact| Q[Rendered-page QA<br/>98% ±2 on reader's PDF]
    Q --> R[Frozen version<br/>released to human]
    R --> H((Human decides:<br/>Submit / Send / Spend))
    T[(Shared tasks + calendar)] <-->|check before remind/create| W
    T <--> C
```

```text
Board state machine
  POSTED --check(other vendor)--> FAIL --revise(same writer, v+1)--> POSTED
  POSTED --check(other vendor)--> PASS --> FROZEN --release--> HUMAN
  any   --check(same vendor)----> VendorConflict (rejected)
  FAIL/POSTED --release---------> BoardError ("nothing reaches the human before PASS")
```

## Quick start

No installs. Python 3.9+.

```bash
git clone https://github.com/NickW3101/governed-ai-workflow-hub && cd governed-ai-workflow-hub

python -m hub demo                       # full writer -> checker -> fix -> PASS loop
python -m hub gate --facts examples/facts.synthetic.json --doc examples/draft_v1.md
python -m hub sanitize examples/sanitizer_sample.txt --name "Maria Alvarez" --name Alvarez
python -m hub score --impact 4 --reach 4 --data 3 --effort 2 --risk 2
python -m hub remind --who "Acme Builders" --action "send thank-you note" --books examples/shared_books.synthetic.json

pip install pytest && pytest -q          # 56 tests, including JS/Python parity and a publish gate
```

Open `docs/index.html` in any browser for the interactive demo. It needs no server.

<details><summary>Sample output: <code>python -m hub demo</code></summary>

```text
== same-vendor checker rejected: checker Same-vendor bot and writer Writer bot share vendor 'vendor-a'; an independent check needs a different vendor
VERDICT: FAIL  (2 verified, 5 to fix)
  OK   line 6 cites F-01
  OK   line 7 cites F-02
  FIX  line 8 [scope] Led the rebuild of the listing syndication feed.
       fix: Use the wording the source supports: "Partnered with developers to rebuild the listing syndication feed." (F-07)
  FIX  line 9 [correction] Customer satisfaction of 89% across sales roles.
       fix: Change '89%' to '90%'.
  ...
== release blocked: nothing reaches the human before a PASS verdict
VERDICT: PASS  (6 verified, 0 to fix)
== heartbeat verified by re-read: True
```
</details>

## Repository layout

```text
hub/                 Python package (standard library only)
  sot_gate.py        source-of-truth gate          board.py        review board
  sanitizer.py       PII/NPI redaction             webhook.py      credential-safe ping
  coordination.py    check-before-remind/create    pagefill.py     rendered-page QA
  usecase.py         use-case scorer + ROI         claims.py       claim + number extraction
  __main__.py        CLI
docs/                GitHub Pages site (index.html + assets/hub.js), protocols, case study
examples/            synthetic facts, drafts, shared task books, sanitizer sample
tests/               pytest suite (unit, CLI, local-server webhook, JS parity, publish gate)
EVIDENCE.md          what is production, what is rebuilt, what is withheld
```

## Honest status

| Piece | Status |
|---|---|
| Review Board protocol | The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. `board.py` is the portable implementation of that protocol. |
| Source-of-truth gate | A production governance rule. `sot_gate.py` is a **new reference implementation (November 27, 2026)**. In production the rule ran as a written skill plus the checker's workflow, not as a standalone script. |
| Webhook | The production helper ran November 15 through November 26, 2026, on a host platform's credential injector. `webhook.py` is a portable rebuild of the same design. |
| Coordination rules | Followed daily by three assistants from November 22, 2026. `coordination.py` encodes them. |
| Demos and sample data | Synthetic. The candidate "Sam Whitaker," the drafts and the task books are invented. |

Full file-by-file tiers are in [EVIDENCE.md](EVIDENCE.md).

