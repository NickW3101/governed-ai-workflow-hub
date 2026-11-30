
"""governed-ai-workflow-hub: inspectable governance for multi-assistant AI work.

Modules
-------
claims       Claim extraction and number normalization.
sot_gate     Source-of-truth gate: every claim is cited to a fact or flagged with a fix.
board        Writer/checker review board with cross-vendor enforcement and an append-only log.
sanitizer    PII/NPI redaction that runs before text reaches any model.
webhook      Credential-safe wake-up ping (host allow-list, no redirects, secret never logged).
coordination Check-before-remind and check-before-create rules for shared assistant tasks.
usecase      Weighted AI use-case scorer and adoption ROI model.

Standard library only. Python 3.9+.
"""

__version__ = "1.0.0"

