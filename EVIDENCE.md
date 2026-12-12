
# Evidence tiers

Every file here is one of four tiers. If something is rebuilt or synthetic, it says so.

| Tier | Meaning |
|---|---|
| PRODUCTION RULE | A rule that governed the live system. Published here as a sanitized summary. |
| REBUILT | New code written November 27, 2026, implementing a production rule or design. It is not the original file. |
| SYNTHETIC | Invented data for demos and tests. |
| WITHHELD | It exists but is not published (private or personal). |

| Path | Tier | Notes |
|---|---|---|
| docs/protocols/BOARD_PROTOCOL.md | PRODUCTION RULE | The original workflow ran November 15 through November 26, 2026, and this repository is the later clean-room rebuild. |
| docs/protocols/GATE_RULES.md | PRODUCTION RULE | Sanitized summary of the source-of-truth gate |
| docs/protocols/INCIDENT_DUAL_SOURCE_OF_TRUTH.md | PRODUCTION RULE | Nov 18, 2026 incident and the rule it produced |
| docs/protocols/COORDINATION_PROTOCOL.md | PRODUCTION RULE | Three-assistant coordination rules, from Nov 22, 2026 |
| docs/protocols/WEBHOOK_DESIGN.md | PRODUCTION RULE | Design rules of the 42-line production helper |
| docs/case-studies/RENDERED_PAGE_QA.md | PRODUCTION RULE (reconstructed write-up) | Write-up reconstructed from the November 2026 document-compiler project record |
| hub/*.py | REBUILT | Clean, portable implementations of the rules above, standard library only |
| docs/index.html, docs/assets/hub.js | REBUILT | Browser demo. The engine is tested for parity with `hub/` |
| examples/* | SYNTHETIC | Invented candidate, drafts, tasks and sanitizer sample |
| The governing facts document | WITHHELD | Private. `examples/facts.synthetic.json` shows its shape |
| Board entries, verdict history, reconciliation logs | WITHHELD | They contain personal and operational detail. The protocol is published; the history is not |
| Original webhook helper | WITHHELD | Depends on a host platform's private credential module. The design is in WEBHOOK_DESIGN.md |

