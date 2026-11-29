# Final presentation build

Canonical content: `docs/slides_final_draft.md`. Windows desktop PowerPoint and the existing repository Python environment are required. The build installs nothing and performs no modeling, retrieval or label changes.

```powershell
python -X utf8 scripts/12_build_deck.py --prepare-only
python -X utf8 scripts/12_build_deck.py --figures
python -X utf8 scripts/presentation/audit_rebuild.py .
```

`--figures` invokes `clarity_assets.py`, which uses the saved aggregate measurements and the explicitly conceptual overlap example. Old figure generators and assets remain preserved. Without options, the builder reuses existing figures. `--prepare-only` validates source/assets without opening PowerPoint. `--render-only` exports an already matching saved PPTX and retains its last full-build layout measurements.

`deck_source.py` parses content, notes, image paths, tables, roles and times. `build_powerpoint.ps1` authors editable native text, tables, the cohort funnel and the proportional selective composition bar, embeds research figures at preserved aspect ratios, and saves the actual PPTX before reopening it for native PNG and PDF exports. Keep the script encoded with exactly one UTF-8 BOM for Windows PowerShell.

Outputs: `results/final_presentation.pptx`, `results/final_presentation_review.pdf`, and `results/figures/deck_preview_final/Slide1.PNG` through `Slide32.PNG`. Current metadata is under `results/figures/final_presentation_updated/clarity_2026_11_29/`. After rebuilding, inspect all actual renders before recording completed inspections and their hashes in `visual_review.json`. Changed renders invalidate prior review hashes. Automated text-fit and claim checks supplement visual review.

`audit_rebuild.py` verifies saved research claims, conceptual arithmetic, hashes, roles/timing, embedded notes, package integrity, output dimensions, native evidence values, table arithmetic, text fit and completed visual review. Earlier one-time Markdown migration scripts should not be run during routine rebuilding because they would replace current edits. See `results/final_presentation_build_summary.md` for the current revision and limitations.
