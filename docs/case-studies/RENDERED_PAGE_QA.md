
# Case study: verify in the renderer the reader uses

> **Evidence tier: RECONSTRUCTED** from the project record of the document-compiler work (November 2026), folded into this hub as `hub/pagefill.py`. The original compiler's bullet library is not published because it is live application material.

| What happened | Why it happened | Rule it produced |
|---|---|---|
| Documents the tooling reported at 95% page fill measured 77 to 81% in the reader's renderer. A human caught it; the tooling had not. | Fill was measured in a substitute renderer that draws the same document 15 points taller. Precise, and wrong. | Measure on the reader's own PDF export. Standard: one page at 98% fill, ±2. The check is mechanical (`hub/pagefill.py`), not eyeballed. |
| One fact needed to change across dozens of tailored documents; hand edits invited drift. | Each document was its own artifact instead of a view over one library. | One shared library, one assembler, per-role slices. A fact edit is made once. |
| The checker kept catching claims that had quietly changed between versions. | Documents were patched from prior versions, so yesterday's error became today's template. | Build every document fresh from the source of truth plus the live posting. |

**The adoption lesson.** Tools that verify in their own sandbox produce confident, precise, wrong answers. That is the same failure as an AI rollout that demos well and fails in the field, and the fix is the same: move the check to the real environment and make it mechanical.

