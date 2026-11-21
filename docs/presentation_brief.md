# Brief: build the final presentation for a VIP research project

You are building the final slide deck for a two-person undergraduate research project
(Vertically Integrated Projects course, Fall 2026). Follow this brief exactly.

## 0. Where everything is on this laptop

Repo root: `/Users/granteastwood/projects/ml-outage-cause-identification`

| What | Absolute path |
| --- | --- |
| This brief | `/Users/granteastwood/projects/ml-outage-cause-identification/docs/presentation_brief.md` |
| Existing finished deck (same content as below; use it as a reference or starting point) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/final_presentation.pptx` |
| Script that builds that deck (slide text and notes live in `SLIDES`) | `/Users/granteastwood/projects/ml-outage-cause-identification/scripts/12_build_deck.py` |
| PNG previews of each existing slide | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/deck_preview/` |
| Funnel chart (Data slide) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/funnel.png` |
| System diagram (System overview slide) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/pipeline.png` |
| AMI vs. k chart (Result 1) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/ami_by_k.png` |
| National styles traces (Result 2) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/signatures.png` |
| Timing vs. shape AUC chart (Result 3) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/ablation_auc.png` |
| Timing by era chart (Result 4) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/slides/timing_by_era.png` |
| Demo card: Iraq exam shutdown | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/demo/612072a4abaf-r3658.png` |
| Demo card: Egypt cable cut | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/demo/612072a4abaf-r3856.png` |
| Demo card: unlabeled Chad (backup) | `/Users/granteastwood/projects/ml-outage-cause-identification/results/figures/demo/612072a4abaf-r1890.png` |
| All results, decisions and caveats (source of truth for numbers) | `/Users/granteastwood/projects/ml-outage-cause-identification/NOTES.md` (section "Results on documented outages") |
| Clustering / supervised / protocol / era reports | `/Users/granteastwood/projects/ml-outage-cause-identification/results/clustering_report.md`, `supervised_report.md`, `protocol_comparison.md`, `timing_baseline_report.md` (same folder) |
| How to run everything, incl. the demo | `/Users/granteastwood/projects/ml-outage-cause-identification/README.md` |
| How the two team members' work fits together | `/Users/granteastwood/projects/ml-outage-cause-identification/docs/handoff.md` |

If a figure needs to change, don't edit the PNG: the scripts in `scripts/` regenerate them
(see the README). Python is at `.venv/bin/python` inside the repo.

## 1. Hard requirements (from the course guidelines)

- **Length:** a 15–20 minute talk. Be selective; don't run over.
- **Purpose:** the deck must work as a guide for *future* VIP students to the project's research
  goals, methods, results, limitations and next steps.
- **Required sections, in this order:**
  1. **Research goal:** the problem statement (with motivation) and the intended outcome.
  2. **Methods:** models, tools, testing and analysis methodology. **Must include how/if AI was
     used.** Must include the major challenges and how they were addressed.
  3. **Results / findings:** outcomes, **including how results were validated**, and a **demo**.
  4. **Limitations:** e.g. data or compute.
  5. **Next steps:** high level on the slides.
- Separately, the team's documentation (not this deck) needs a problem statement for the next
  phase (Spring 2027). Include it as one slide here too.

## 2. Context

- **Team:** Michael Kolby and Grant Eastwood. Final presentation: **December 3, 2026**.
- **Audience:** the instructor and classmates. They saw earlier progress updates, but don't
  assume they remember details.
- **Topic:** IODA (Internet Outage Detection and Analysis, Georgia Tech) detects Internet
  outages worldwide from three signals: **BGP** (routing), **Active Probing** (reachability) and
  an Internet **telescope** (IBR). The project asks whether outage *signatures* in these signals
  can identify causes, especially **government-ordered shutdowns**, using Access Now's
  **#KeepItOn** records as confirmed shutdowns.

## 3. Rules for content

- **Every number below is real. Don't change, round or add numbers.** If a slide seems to need
  a number that isn't here, check `NOTES.md`; if it isn't there either, leave it out.
- Don't invent results, charts or quotes. Charts come only from the figure files in section 0.
- At most ~5–6 short bullets per slide. Detail goes in the speaker notes.
- Text marked `[TODO …]` is a placeholder the team must fill. Keep it visible (e.g. orange
  text) so it isn't missed.
- Use plain, direct language. Define jargon once (AMI, AUC, leave-one-country-out).

## 4. Design

- **16:9.** White background; a clean academic style. Sans-serif font (Arial). Titles ~28 pt
  bold; body 18–22 pt; never below 14 pt.
- **Colors:** text near-black `#0B0B0B`, secondary gray `#52514E`, one accent blue `#2A78D6`
  (thin bar or section label). The figures use blue `#2A78D6` and orange `#EB6834`; don't
  recolor them.
- **On every content slide:** a small uppercase section label above the title (RESEARCH GOAL /
  METHODS / RESULTS / LIMITATIONS / NEXT STEPS / BACKUP), and a footer
  "Kolby & Eastwood · VIP Fall 2026 · Internet Outage Cause Identification" with the slide number.
- **Figures:** keep aspect ratio, never stretch. Charts sit beside bullets (split layout) or
  full width with a one-line caption below.
- Put each slide's speaker notes in the slide's notes field.

## 5. Slides

### 1. Title
- **Recurring Signatures in Internet Outages**
- Subtitle: Finding government-ordered shutdowns in IODA measurements with clustering and supervised learning
- Michael Kolby · Grant Eastwood · VIP Fall 2026 · Final presentation · December 3, 2026
- *Notes:* (~20 s) Can the shape and timing of an Internet outage tell us why it happened, especially whether a government ordered it?

### 2. The problem (RESEARCH GOAL)
- **IODA** (Georgia Tech) watches Internet connectivity worldwide through three signals: **BGP** routing, **Active Probing** and an Internet **telescope** (IBR)
- It flags thousands of outages, but working out **why** one happened (cable cut, power, a government shutdown) is manual: analysts cross-check signals, news and operator reports
- The signals often disagree (probes fail while routes stay up), so the cause isn't obvious
- Instructor feedback (Oct 15) made **government-ordered shutdowns** the priority, using Access Now's **#KeepItOn** records as confirmed cases
- *Notes:* Presenter Grant (~1 min). Automating cause labels would cut manual investigation and make IODA's reports more consistent.

### 3. Research goal and questions (RESEARCH GOAL)
- **Goal:** find recurring outage *signatures* in IODA measurements, and test how well they line up with documented causes, especially shutdowns
- **Q1 (primary):** can unsupervised clustering find recurring signatures?
- **Q2:** do those signatures align with documented causes and #KeepItOn shutdowns?
- **Q3:** which characteristics best separate shutdowns from ordinary outages?
- **Q4:** how does a supervised shutdown classifier compare?
- **Intended outcome:** a reproducible dataset and pipeline the next VIP team can build on
- *Notes:* Presenter Grant (~1 min). We started with supervised cause prediction; on Oct 29 we moved to clustering first, because only 1,020 of 7,183 records have a cause and over half of those say "Unknown". Supervised stayed as a comparison.

### 4. Data (METHODS): bullets on top, `funnel.png` below
- **IODA outage documentation:** 7,183 manually investigated records, 2018–2024
- **IODA API:** raw BGP / Active Probing / telescope time series, publicly available **only from January 2022**
- **#KeepItOn** (Access Now), 2018–2025: confirmed government shutdowns
- **Destination Unreachable** (SIGCOMM '23): 2018–21 outages with causes, no signal data
- *Notes:* Presenter Michael (~1.5 min). A sweep of six countries quarterly from 2018 to 2025 showed the public API has no BGP/AP/telescope data before 2022-01-18. Funnel: 7,183 records → 4,915 with resolved entities and features → 4,098 clustered (72 h or less, no duplicate, complete features) → 222 with a shutdown/outage label.

### 5. System overview (METHODS): full-width `pipeline.png`
- Caption: Two workstreams joined by one shared file. Every number in this talk is regenerated by scripts in the repo (README lists the run order).
- *Notes:* Presenters both, Michael for the top row and Grant for the bottom row (~1.5 min). Michael's side resolves each documented record to an IODA entity and UTC window, pulls BGP, Active Probing and telescope data with caching and a request ledger, and computes shape features. Grant's side builds shutdown labels from #KeepItOn, adds timing features, and runs the clustering, supervised and validation scripts.

### 6. Features, models and validation (METHODS)
- **Shape features** (per signal, relative to the pre-outage baseline): relative and deepest drop, longest drop, persistence, recovery level, BGP–Active Probing overlap
- **Timing features:** local start hour, 24-hour recurrence, duration
- **Clustering:** Ward hierarchical (main) and complete linkage, fit **separately per scope** (country / region / ASN); K-means as a baseline
- **Internal validation:** silhouette, Davies–Bouldin, BetaCV, bootstrap stability
- **External validation:** AMI vs. shutdown labels, permutation test, 95% CI by **resampling countries**
- **Supervised:** logistic regression and random forest, tested **leave-one-country-out**
- *Notes:* Presenters Michael (features) and Grant (validation) (~1.5 min). Labels are never features; they're only used for validation. The two key design choices are clustering each scope separately and always validating grouped by country, because three countries supply most shutdown labels.

### 7. Getting the labels right (METHODS)
- Only **253 of 4,915** observations have a documented cause, so we added #KeepItOn shutdowns
- The published matching rule (same country, start within −1 / +2 days) **over-matched**: **350 of 515** matches came from subnational or months-long #KeepItOn records
- **Strict rule:** documented shutdown cause, or a *nationwide* #KeepItOn record of 30 days or less; documentation wins when the two disagree
- Removed **115 duplicate** records of the same incident
- Result: **176 shutdowns / 46 ordinary outages**; Iran, Iraq and Syria ≈ 80% of shutdowns
- *Notes:* Presenter Grant (~1 min). For example, a district-level shutdown in Telangana would otherwise label every Indian outage that week as a shutdown. The loose rule is kept as a sensitivity check.

### 8. How we used AI (METHODS): required by the guidelines
- **Grant:** Claude Code (Anthropic) as a coding and analysis assistant. It wrote and ran the pipeline scripts, tests and figures, and drafted documentation and these slides
- `[TODO Michael: AI tools you used and for what]`
- **TypeSafe Jev** was tested in the team's documentation tool to judge whether alerts are real; a cause question was tried and dropped (it only echoed the Scope field)
- AI output was treated as a draft until checked against the data. Review caught real errors: label over-matching, a scaling artifact that created a fake cluster, a fragile choice of k, and misquoted numbers in drafts
- *Notes:* Presenters both (~1 min). Every number on these slides is regenerated by a script, not typed in by hand.

### 9. Challenges and how we handled them (METHODS)
- **No public signals before 2022** → focused on 2022+; used 2018–21 data for timing-only tests
- **Flaky API** (intermittent errors, a 4-day gap in Sept 2023) → retries, caching, a request ledger
- **Messy documentation** (country aliases, reversed or blank times) → entity and time resolution, 1,430 alias mappings
- **Label noise and duplicate records** → strict matching rule and a duplicate flag
- **A rare yes/no feature dominated the clustering** → kept binary features as 0/1
- **Two people, two pipelines** → one shared feature file, scripted outputs, a handoff doc
- *Notes:* Presenters Michael (first three) and Grant (last three) (~1 min).

### 10. Result 1: clustering finds structure only within a scope (RESULTS): split with `ami_by_k.png`
- **Country-level outages:** agreement with shutdown labels **AMI 0.14–0.20** at every k
- **All scopes mixed:** 0.02–0.05
- A country-wide drop and one ISP's drop aren't the same kind of event
- Michael's complete-linkage runs on the same rows agree; Ward is more stable
- *Notes:* Presenter Grant (~1.5 min). The whole k range is shown on purpose: the silhouette-best k moved when 2% duplicate records were removed, but the gap held at every k. Be upfront: when countries are resampled, the interval's lower end is near zero, and without Iran, Iraq and Syria AMI is about 0.07. Ward stability 0.60–0.81 (country 0.88–0.92 in Michael's runs) vs. 0.14–0.60 for complete linkage.

### 11. Result 2: shutdowns come in national styles (RESULTS): full-width `signatures.png`
- Caption: Syria cuts everything; Iraq cuts partially at the same hour on exam days; Iran's shutdowns barely register in BGP or Active Probing; cable cuts dent Active Probing while routes stay up.
- *Notes:* Presenter Grant (~1.5 min). Country-level Ward clusters with real traces of labeled outages near each cluster's centre: total blackout (40 outages, labeled 32 shutdown / 0 outage), partial step cut (144; 44 / 9), barely visible (130; 12 / 10), Active Probing–only dip (233; 7 / 12). There's no single shutdown signature. Part of the agreement with labels is "cluster ≈ country", and that's the finding. Iran matches *Gaps in the Record*: mobile and throttling shutdowns are nearly invisible to these signals. The overall labeled base rate is 75% shutdowns.

### 12. Result 3: timing beats signal shape (RESULTS): split with `ablation_auc.png`
- Tested on countries the model **never saw**
- **Timing alone: AUC 0.90**
- Signal shape alone: 0.62; adding it to timing doesn't help (0.82)
- Michael's notebook reproduces this: timing 0.89, + signals 0.85, + cluster label 0.93 (interval includes 0)
- Random folds would report up to 0.96: the model memorizes countries
- *Notes:* Presenter Grant (~1.5 min). Country-level outages, random forest. Signal shape is country-specific, so it doesn't transfer; shape tells you *how* a shutdown happened, timing tells you *whether* it's one. Only 46 labeled ordinary outages, so the intervals are wide.

### 13. Result 4: the timing signature holds across eras (RESULTS): split with `timing_by_era.png`
- Trained on **2018–21 only** → **AUC 0.89** on 2022+ country-level outages
- 43–47% of shutdowns start **04:00–08:00 local**, vs. 11–15% of ordinary outages
- 34–56% of shutdowns **recur at 24 h**; ordinary outages never do
- Matches *Destination Unreachable* and *Gaps in the Record* on a new population
- *Notes:* Presenter Grant (~1 min). No 2022+ data was used for training, and IODA's measurement setup changed in 2022, so this is a strong check that the pattern is real.

### 14. Demo: one outage at a time (RESULTS): the Iraq and Egypt demo cards stacked on the left, bullets on the right
- For any country-level outage: its trace, its signature cluster, and a shutdown probability from a timing model **trained without that country**
- Iraq exam shutdown → **97%**
- Egypt cable cut → **6%**
- Unlabeled Chad, May 2024: shutdown-like shape, model unsure (**43%**); a candidate to verify
- (sub-bullet) Live: `.venv/bin/python scripts/11_demo.py --country IQ --date 2023-06-21` (run from the repo root)
- *Notes:* Presenter Grant (~1.5 min). Run it live if time allows, otherwise talk through the cards. The label is revealed last.

### 15. Limitations (LIMITATIONS)
- **Selection bias:** only documented IODA outages and #KeepItOn cases; ~79% of labels are shutdowns
- **Few negatives:** 46 labeled ordinary outages (2022+), so confidence intervals are wide
- **Country concentration:** without Iran, Iraq and Syria, cluster–label agreement drops to ~0.07
- **Invisible shutdowns:** mobile, throttling and app-level blocks barely show in BGP or Active Probing
- **Data:** no public signals before 2022; uneven telescope coverage; recurrence is measured among *documented* records
- *Notes:* Presenter Michael (~1 min). Recurrence partly reflects documentation practice: exam seasons get documented day after day. Countries spanning several time zones use one zone for local hour.

### 16. Next steps (NEXT STEPS)
- **More non-shutdown labels:** IODA's internal 2022+ investigated list, Cloudflare Radar, IODA reports
- **More signals:** telescope drop features, Google traffic, mobile-specific data for "invisible" shutdowns
- **Region-level analysis** matched to subnational #KeepItOn records (731, mostly India)
- **Link records of one incident** across country, region and ASN
- **Verify candidate shutdowns** the clusters surfaced (Chad 2024-05-13; Niger 2023-05-16/19)
- **Prototype:** score live IODA alerts with the timing model
- *Notes:* Presenter Michael (~1 min). The full list with detail is in the documentation and NOTES.md.

### 17. Proposed problem for Spring 2027 (NEXT STEPS)
- Large statement text: *Can a timing-first shutdown detector, combined with per-country signal signatures, flag likely government-ordered shutdowns in IODA's live alert stream, and how well does it hold up in countries with no labeled history?*
- Small bullets: Starting point: this repo's pipeline, labels and leave-one-country-out evaluation · Biggest unlock: more labeled non-shutdown outages
- *Notes:* (~30 s) This is also the problem statement in the documentation.

### 18. Thank you · Questions?
- Code and data: github.com/eastwoodgrant/ml-outage-cause-identification
- Start with README.md → NOTES.md → docs/handoff.md
- Reports: results/clustering_report.md, supervised_report.md, protocol_comparison.md

### 19. Backup: Ward vs. complete linkage, one protocol (BACKUP): table
| Scope | Method | n | k | Stability | AMI | AMI 95% CI (by country) |
| --- | --- | --- | --- | --- | --- | --- |
| asn | Complete, 7 feat. | 2696 | 4 | 0.423 | 0.143 | [-0.061, 0.463] |
| asn | Ward, 11 feat. | 2696 | 7 | 0.669 | 0.090 | [-0.016, 0.306] |
| region | Complete, 7 feat. | 802 | 6 | 0.492 | 0.068 | [-0.076, 0.305] |
| region | Ward, 11 feat. | 802 | 4 | 0.596 | 0.063 | [-0.044, 0.519] |
| country | Complete, 7 feat. | 482 | 2 | 0.444 | 0.309 | [-0.013, 0.531] |
| country | Ward, 11 feat. | 482 | 4 | 0.806 | 0.197 | [-0.007, 0.494] |
- Caption: Same rows for both methods; k chosen without labels; scripts/09_compare_protocols.py. (Source: `results/protocol_comparison.md`.)

### 20. Backup: pitfalls we hit (BACKUP)
- **Scaling a rare binary feature** (24 h recurrence) gave it a z-score near 5 and created a "daily-recurring" cluster that disappeared once it stayed 0/1
- **Choosing k by silhouette** was fragile: removing 2% duplicate records moved k from 3 to 8. We report every k from 3 to 8
- **Random cross-validation folds** inflated AUC by up to 0.3 because the model learns each country's style
- **A published matching rule** over-matched on a different population

## 6. Before you hand it back

- **Required sections:** check each one in section 1 has a slide, including AI use, challenges, validation, the demo and limitations.
- **Numbers:** check every number against this brief (or `NOTES.md`).
- **Placeholders:** the `[TODO Michael …]` line must still be visible.
- **Timing:** 18 main slides at about 1 minute each fits 15–20 minutes. If the deck runs long, cut from the backups first, never from the required sections.

Keep this brief in sync with `scripts/12_build_deck.py` if either one changes.
