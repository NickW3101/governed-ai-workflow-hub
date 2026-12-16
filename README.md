# Governed AI Workflow Hub

**A reference implementation of four governance controls for AI-assisted document workflows. It makes no model calls; it enforces the rules around them.** It checks claims against one source of truth, compares vendor labels for independent review, redacts personal data before text reaches a model, and gives assistants shared rules for working from the same records.

[**Browser demo**](https://nickw3101.github.io/governed-ai-workflow-hub/) (runs in your browser with synthetic data; it calls no live model) · `python -m hub demo` (no install, standard library only) · 62 tests

[![Tests](https://github.com/NickW3101/governed-ai-workflow-hub/actions/workflows/tests.yml/badge.svg)](https://github.com/NickW3101/governed-ai-workflow-hub/actions/workflows/tests.yml)

> **What is real here, and what is not:** the controls, protocols, and incident history come from my personal multi-assistant workflow (Nov 2026), rebuilt clean-room. The original personal workflow wired the same gates between live models; this repo's code compares vendor labels and calls no model. That workflow ran November 15-26, 2026: single user, 12 days of live use, no external users. Every name, draft, and dataset in the demo and examples is synthetic and labeled as such, including the demo candidate, Sam Whitaker. File-by-file tiers are in [EVIDENCE.md](EVIDENCE.md).

**Contents:** [The problem](#the-problem) · [What I built](#what-i-built) · [What each control does](#what-each-control-does) · [How these controls apply across a company](#how-these-controls-apply-across-a-company) · [Architecture](#architecture) · [Quick start](#quick-start) · [Repository layout](#repository-layout)

---

## The problem

A model wrote a false claim with confidence. Two assistants checked different documents that each claimed to be the source of truth. A credential landed in a log. A page that measured 95% full came out 77 to 81% full in the reader's renderer. All four problems were caught in a live multi-assistant workflow. The rules that came out of those incidents now run as code in this repo. In a company, the same failures reach customers, regulators, and leaders; the section [How these controls apply across a company](#how-these-controls-apply-across-a-company) shows how each control translates.

## What I built

I use several AI assistants in my own workflow, and wrote rules and a reference implementation to keep them consistent. The record includes passes and failures. Anyone can run, test, and use these controls. (Provenance for every piece is in [Personal workflow history and rebuild](#personal-workflow-history-and-rebuild) and [EVIDENCE.md](EVIDENCE.md).)

| Control | What it enforces | Code |
|---|---|---|
| **Source-of-truth gate** | Every checkable claim cites a fact in one governing file or gets the exact fix. A document with no checkable claims gets a NO CLAIMS verdict, never a pass. Numbers are normalized ($11.2M = $11.2 million), wording like "led" can't overstate someone's role, credentials must match exactly, and dated corrections block stale figures. | `hub/sot_gate.py` |
| **Review Board** | One vendor writes, a *different* vendor checks (same-vendor checks are rejected). Revisions are new versions. A human sees the output only after a PASS. The audit log is append-only and can be replayed. The board verifies heartbeats by reading them again. | `hub/board.py` |
| **PII/NPI sanitizer** | Redacts emails, SSNs, Luhn-valid cards, dates of birth, loan numbers, phones, street addresses and caller-supplied names, the nonpublic personal information (NPI) a mortgage file carries, *before* text reaches a model. Names are only caught when supplied, so the result always flags that a human read is still needed for names. It never calls a no-match "clean." | `hub/sanitizer.py` |
| **Credential-safe webhook** | A standalone notifier: pings the checker when the writer posts work (it is not wired into the board in this repo). The host allow-list is checked before the secret is read, redirects are refused, the secret never reaches logs, and it retries once and then falls back. | `hub/webhook.py` |
| **Coordination rules** | Check before you remind, check before you create, close in the same turn, and report "inconclusive" instead of reminding from memory. | `hub/coordination.py` |
| **Rendered-page QA** | Measures page fill on the reader's own PDF, against one page at 98% ±2. | `hub/pagefill.py` |
| **Use-case scorer + ROI** | Decides which AI workflow gets piloted first, with hard caps for risk and data readiness. It estimates ROI from time saved and states the assumptions. | `hub/usecase.py` |

## How I build

- I wrote the rules, specs, and acceptance tests first, and directed Claude Code to implement them.
- A JS/Python parity gate runs the browser demo's engine and this package against the same fixtures, so the demo cannot drift from the code.
- I review every change against the source of truth before it ships; the suite (62 tests) includes a publish gate.

## What each control does

- **The checker catches wrong claims before release.** It lists fixes by line. The writer revises, and only a version that passes reaches the human. The record from that personal workflow (single user, 12 days of live use, November 15-26, 2026) includes both passes and failures.
- **One facts file for every assistant.** The checker and writer once used different source files ([incident write-up](docs/protocols/INCIDENT_DUAL_SOURCE_OF_TRUTH.md)). Now every verdict cites the fact it checked, so a reference to the wrong file shows up immediately.
- **Fewer repeat reminders.** Assistants close items they've handled so the same question doesn't go back to the human.
- **The scorer decides which workflow goes first.** The scorer and ROI model give each pilot decision a number and state the assumptions.

## How these controls apply across a company

I rebuilt my working system in a clean room. A company needs the same controls when it runs an AI program across teams.

| Here | At company scale |
|---|---|
| One governing facts file, with dated corrections | A single source of truth for claims, figures, and approved wording, owned and versioned |
| A different vendor checks the writer | Independent review before anything reaches a customer, a regulator, or a leader |
| PII sanitizer before any model call | Data-handling rules staff can follow on the job without looking up a policy manual |
| Use-case scorer with risk and data-readiness caps | A steering group can explain its pilot choices using impact first, risk caps, and stated assumptions |
| Coordination rules (check before you remind, close in the same turn) | Fewer false alarms and no duplicate requests in daily work help teams keep trusting the system |

## Architecture

```mermaid
flowchart LR
    F[(Governing facts file<br/>one source of truth)] --> G[Source-of-truth gate]
    D[Draft document] --> S[PII/NPI sanitizer]
    S -->|redacted text| G
    G -->|FAIL: exact fixes by line| D
    G -->|PASS: every claim cited| O[Checked document]
    B[Review Board<br/>compares vendor labels<br/>append-only log] -.-> G
    C[Coordination rules] -.-> B
    U[Use-case scorer + ROI] -.-> O
```

Solid lines: data flow in this repo's code. Dashed lines: supporting controls in the same package. No live models are called anywhere in this repo; the board compares vendor labels only.

```text
Board state machine
  POSTED --check(other vendor)--> FAIL --revise(same writer, v+1)--> POSTED
  POSTED --check(other vendor)--> PASS --> FROZEN --release--> HUMAN
  any   --check(same vendor)----> VendorConflict (rejected)
  FAIL/POSTED --release---------> BoardError ("nothing reaches the human before PASS")
```

## Quick start

No installs for the CLI or the demo. Python 3.9+ (pytest only, for the test suite).

```bash
git clone https://github.com/NickW3101/governed-ai-workflow-hub && cd governed-ai-workflow-hub

python -m hub demo                       # full writer -> checker -> fix -> PASS loop
python -m hub gate --facts examples/facts.synthetic.json --doc examples/draft_v1.md
python -m hub sanitize examples/sanitizer_sample.txt --name "Maria Alvarez" --name Alvarez
python -m hub score --impact 4 --reach 4 --data 3 --effort 2 --risk 2
python -m hub remind --who "Acme Builders" --action "send thank-you note" --books examples/shared_books.synthetic.json

pip install pytest && pytest -q          # 62 tests, including JS/Python parity and a publish gate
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
EVIDENCE.md          what ran live, what is rebuilt, what is withheld
```

## Personal workflow history and rebuild

| Piece | Status |
|---|---|
| Review Board protocol | The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. `board.py` is the portable implementation of that protocol. |
| Source-of-truth gate | A personal-workflow governance rule. `sot_gate.py` is a **new reference implementation (November 27, 2026)**. In the personal workflow the rule ran as a written skill plus the checker's workflow, not as a standalone script. |
| Webhook | The personal-workflow helper ran November 15 through November 26, 2026, on a host platform's credential injector. `webhook.py` is a portable rebuild of the same design. |
| Coordination rules | Followed daily by three assistants from November 22, 2026. `coordination.py` encodes them. |
| Demos and sample data | Synthetic. The candidate "Sam Whitaker," the drafts and the task books are invented. |

See the status of each file in [EVIDENCE.md](EVIDENCE.md).

## License

MIT (see [LICENSE](LICENSE)).

---
Part of Nick Windham's portfolio: [github.com/NickW3101](https://github.com/NickW3101)

