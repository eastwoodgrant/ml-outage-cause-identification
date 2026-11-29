# Updated final presentation figures and checks

The review document is `docs/slides_final_draft.md`. Its 15 main slides have a 900-second outline budget. Thirteen optional backups preserve supporting experiments. The original draft is archived at `docs/archive/slides_final_draft_before_2026-11-28_revision.md`.

This directory contains 17 new presentation figures, their provenance registry and reproducibility helpers. Original research figures, notebooks, source labels, `results/final_presentation.pptx` and `scripts/12_build_deck.py` remain unchanged.

From the repository root, with the existing Python environment:

```powershell
python results/figures/final_presentation_updated/build_figures.py .
python results/figures/final_presentation_updated/write_markdown.py .
python results/figures/final_presentation_updated/audit_presentation.py .
```

`build_figures.py` reads saved tables and the saved complete-linkage tree. It does not fit new models or retrieve data. It preserves the archive once and checks protected source hashes before regenerating images. `write_markdown.py` regenerates the proposed presentation, including its authored notes. Run it only when intending to replace edits made directly to the current Markdown. `audit_presentation.py` writes `results/final_presentation_claim_audit.md` and checks counts, claims, links, PNG integrity, source preservation and the talk budget.

The figure registry labels conceptual illustrations separately from experimental charts. Blue/orange identify BGP/Active Probing in signal plots. Blue/orange/purple identify signal/timing/combined configurations in model comparisons. Unknown labels use gray.

The corrected final evaluation is authoritative for specific-cause held-out results. Earlier scope, binary supervised and cross-era results retain their original populations and targets. No new confirmed labels are assigned. The legacy GMM held-out replay discrepancy and missing original feature-builder script remain disclosed limitations.

The presentation claim audit lists sources, denominators and caveats. Team review must confirm speaking assignments and rehearse timing before rebuilding the PowerPoint. Reading the detailed reference notes verbatim would exceed the intended duration; the delivery-focus paragraphs are the concise outline.
