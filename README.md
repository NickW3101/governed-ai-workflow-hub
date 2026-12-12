
# Governed AI Workflow Hub

**This hub checks AI output before release.** It checks claims against one source of truth, assigns review to a different vendor, redacts personal data, protects credentials in the webhook, and gives several assistants rules for working from the same records.

[**▶ Browser demo**](https://nickw3101.github.io/governed-ai-workflow-hub/) (runs deterministically in your browser with synthetic data; it calls no live model: the production design wires the same gates between live models) · `python -m hub demo` (no install, standard library only) · 62 tests

> **What is real here, and what is not:** the controls, protocols, and incident history are real production work, rebuilt clean-room. Every name, draft, and dataset in the demo and examples is synthetic and labeled as such, including the demo candidate. File-by-file tiers are in [EVIDENCE.md](EVIDENCE.md).

---

## The problem

A page that measured 95% full came out 77 to 81% full in the reader’s renderer. A model wrote a false claim with confidence. Two assistants checked different documents that each claimed to be the source of truth. A credential landed in a log. All four problems were caught in a live multi-assistant workflow. The rules that came out of those incidents now run as code in this repo.

## What I built

I run a multi-assistant AI system with a shared source-of-truth file, task tracking, and verification rules. The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. The record includes passes and failures from that period. Anyone can run, test, and use these controls.

| Control | What it enforces | Code |
|---|---|---|
| **Source-of-truth gate** | Every checkable claim cites a fact in one governing file or gets the exact fix. A document with no checkable claims gets a NO CLAIMS verdict, never a pass. Numbers are normalized ($11.2M = $11.2 million), wording like “led” can’t overstate someone’s role, credentials must match exactly, and dated corrections block stale figures. | `hub/sot_gate.py` |
| **Review Board** | One vendor writes, a *different* vendor checks (same-vendor checks are rejected). Revisions are new versions. A human sees the output only after a PASS. The audit log is append-only and can be replayed. The board verifies heartbeats by reading them again. | `hub/board.py` |
| **PII/NPI sanitizer** | Redacts emails, SSNs, Luhn-valid cards, dates of birth, loan numbers, phones, street addresses and caller-supplied names *before* text reaches a model. Names are only caught when supplied, so the result always flags that a human read is still needed for names. It never calls a no-match "clean." | `hub/sanitizer.py` |
| **Credential-safe webhook** | Notifies the checker as soon as the writer posts work. The host allow-list is checked before the secret is read, redirects are refused, the secret never reaches logs, and it retries once and then falls back. | `hub/webhook.py` |
| **Coordination rules** | Check before you remind, check before you create, close in the same turn, and report "inconclusive" instead of reminding from memory. | `hub/coordination.py` |
| **Rendered-page QA** | Measures page fill on the reader's own PDF, against one page at 98% ±2. | `hub/pagefill.py` |
| **Use-case scorer + ROI** | Decides which AI workflow gets piloted first, with hard caps for risk and data readiness. It estimates ROI from time saved and states the assumptions. | `hub/usecase.py` |

## How this was built

I wrote the rules, specs, and acceptance tests, and directed Claude Code to implement them.

## The business result

- **The checker catches wrong claims before release.** It lists fixes by line. The writer revises, and only a version that passes reaches the human. The production record includes both passes and failures.
- **One facts file for both assistants.** The checker and writer once used different source files ([incident write-up](docs/protocols/INCIDENT_DUAL_SOURCE_OF_TRUTH.md)). Now every verdict cites the fact it checked, so a reference to the wrong file shows up immediately.
- **Fewer repeat reminders.** Assistants close items they’ve handled so the same question doesn’t go back to the human.
- **Which workflow goes first?** The scorer and ROI model give each pilot decision a number and state the assumptions.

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
EVIDENCE.md          what is production, what is rebuilt, what is withheld
```

## Production history and rebuild

| Piece | Status |
|---|---|
| Review Board protocol | The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. `board.py` is the portable implementation of that protocol. |
| Source-of-truth gate | A production governance rule. `sot_gate.py` is a **new reference implementation (November 27, 2026)**. In production the rule ran as a written skill plus the checker's workflow, not as a standalone script. |
| Webhook | The production helper ran November 15 through November 26, 2026, on a host platform's credential injector. `webhook.py` is a portable rebuild of the same design. |
| Coordination rules | Followed daily by three assistants from November 22, 2026. `coordination.py` encodes them. |
| Demos and sample data | Synthetic. The candidate "Sam Whitaker," the drafts and the task books are invented. |

See the status of each file in [EVIDENCE.md](EVIDENCE.md).

