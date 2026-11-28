# Slide content: final presentation (Dec 3), DRAFT (superseded)

> **Superseded on 2026-11-21 by `results/final_presentation.pptx`**, built by
> `scripts/12_build_deck.py` (edit slide text and speaker notes there, then rebuild).
> This file is kept for its history.


**Status:** draft from the 2026-11-17 results (`NOTES.md` → "Results on documented outages").
Michael and Grant should review it together on Nov 19. Plan to **freeze the numbers by
Nov 26** and only polish after that.

**Brief for the slide-making agent:** ~15-minute final presentation for a two-person course
research project (Michael Kolby, Grant Eastwood). The audience is the instructor and
classmates, who saw our progress updates. Clean and academic: one idea per slide, at most
4–5 short bullets, detail in the speaker notes. Every number below is real, so don't round or
change it. Figures marked "from repo" exist as PNGs at the given path. Figures marked
"illustrative" are conceptual diagrams, not data. Figures marked "from data" use only the
numbers given.

Items marked **[TBD]** need a decision from the team first.

---

## Slide 1: Title

- **Recurring Signatures in Internet Outages**
- Unsupervised analysis of IODA measurements, validated against documented causes and
  #KeepItOn shutdowns
- Michael Kolby · Grant Eastwood · Final Presentation, Dec 3 2026

**Visual:** plain title slide.

---

## Slide 2: The question

- IODA flags thousands of outages; working out **why** each one happened is manual
- Can **unsupervised clustering** of IODA measurements find recurring outage signatures?
- Do those signatures line up with causes, especially **government-ordered shutdowns**?
- Secondary: how does a small **supervised** shutdown classifier compare?

**Speaker notes:** We moved from supervised cause prediction to clustering early on, because
cause labels are scarce and imbalanced. The supervised model is kept as a comparison.

---

## Slide 3: Data

- **4,915** documented IODA outages, 2022–2024 (from 7,183 records after cleaning and
  entity resolution), each with **BGP** and **Active Probing** measurements
- Labels: documented cause, plus **#KeepItOn** shutdown records matched by country and date
- **176 shutdowns / 46 ordinary outages** labeled after filtering; the rest are unlabeled
- Constraint: the public IODA API serves these signals only **from Jan 2022 on**

**Visual (from repo):** `results/figures/slides/funnel.png` (7,183 → 4,915 → 4,098 → 222).

**Speaker notes:** Labels are kept for validation only and are never used as clustering
features. We dropped 115 records that duplicate an earlier record of the same incident.

---

## Slide 4: Getting the labels right

- The standard #KeepItOn match rule (same country, start within −1/+2 days) **over-matched**:
  350 of 515 matches came from *subnational* (338) or months-long (12) records
- Strict rule: documented shutdown cause, **or** a *nationwide* KIO record of ≤ 30 days
- Documentation wins over KIO when they disagree
- Iran, Iraq and Syria still supply ~80% of shutdown labels → **validate by country**

**Visual (from data):** two bars of KIO matches, "loose rule" 515 vs. "strict rule" 165.

**Speaker notes:** For example, a district-level shutdown in Telangana would otherwise label
every Indian outage that week as a shutdown. That's the kind of label noise that silently
inflates results.

---

## Slide 5: Features: describing each outage by its shape

- **Magnitude:** relative and deepest sustained drop, per signal, vs. a pre-outage baseline
- **Duration and persistence:** longest continuous drop, fraction of time depressed
- **Recovery:** post-event level as a % of baseline
- **Overlap:** how much BGP and Active Probing drops coincide
- **Timing** (second feature set): local start hour, 24 h recurrence, duration

**Visual (illustrative):** one annotated signal curve labeled "baseline", "magnitude",
"duration", "recovery", with a second faint curve for "overlap".

**Speaker notes:** Everything is relative to the entity's own baseline, so a big country and a
small ISP are comparable. Shape features were computed by Michael's collection pipeline.

---

## Slide 6: Method

- Agglomerative **Ward** clustering on standardized features, k = 2…10
- Internal validation: silhouette, Davies–Bouldin, BetaCV, **bootstrap stability**
- External validation: **AMI** against shutdown labels, with a permutation test and a
  **95% CI from resampling countries**
- Compared with average / complete linkage and K-means; run on all scopes vs. **per scope**

**Speaker notes:** The country-bootstrap CI is the important addition. Without it, a few
countries with many labeled events make weak results look significant.

**[TBD: confirm]** Ward as the main method, complete linkage as a robustness check. Both
`results/protocol_comparison.md` and Michael's linkage-comparison notebook (stricter
label-free cut rule, same 3,980 rows) find Ward more stable (country 0.88–0.92 vs. 0.14–0.60)
with the same main finding.

---

## Slide 7: Result 1: mixing scopes washes out the signal

- All scopes together: a **severity gradient** (AP-only dip → partial drop → total blackout)
- But agreement with shutdown labels is weak: **AMI 0.02–0.05** for every k from 3 to 8
- **Country-level outages only: AMI 0.14–0.20** for every k from 3 to 8
- A country-wide drop and one ISP's drop aren't the same kind of event

**Visual (from repo):** `results/figures/slides/ami_by_k.png`.

**Speaker notes:** We report the whole k range on purpose. The silhouette-best k moved when we
removed 2% duplicate records, but the gap between country scope and all scopes held at every k.
Michael's complete-linkage method on the same rows agrees (country AMI 0.18–0.31 at every k;
region and ASN weak). Be upfront that the country signal leans on a few countries: when we
resample countries the interval's lower bound is near zero, and without Iran / Iraq / Syria
AMI is ~0.07.

---

## Slide 8: Result 2: shutdowns come in national styles

| Signature | Outages | Labeled shutdown / outage | Mostly |
| --- | --- | --- | --- |
| Total blackout | 40 | 32 / 0 | Syria (exams) |
| Partial step cut, ~06:00 local | 144 | 44 / 9 | Iraq (exams), Comoros, Chad |
| Barely visible | 130 | 12 / 10 | Iran shutdowns + cable cuts |
| AP-only dip, no BGP drop | 233 | 7 / 12 | ordinary outages |

**Visual (from repo):** `results/figures/cluster_examples_shape_country_labeled.png`. Real BGP
(blue) and Active Probing (orange) traces for labeled outages nearest each cluster's centre.
Crop out the empty "C2" row (5 outages, no labels, likely mis-documented end times).

**Speaker notes:** There isn't one shutdown signature. Syria cuts everything; Iraq cuts
partially at the same hour every exam day; Iran's shutdowns barely register in BGP or Active
Probing, consistent with *Gaps in the Record*. Part of the agreement with labels is "cluster ≈
country", and we think that's the finding rather than a flaw.

---

## Slide 9: Result 3: what an ordinary outage looks like

- Cable cuts and technical failures: **Active Probing dips, BGP mostly holds**
- Gradual or noisy, partial, no fixed start time, no daily repeat
- Shutdowns: abrupt start *and* end, BGP and AP drop together

**Visual (from repo):** crop the bottom row of the same figure (EG 2023-05-11 cable cut,
SO 2024-08-19 cable cut, MW 2022-04-18 technical) next to the Syria and Iraq rows.

---

## Slide 10: Supervised comparison: timing beats shape across countries

| Features (leave-one-country-out AUC) | All scopes | Country scope |
| --- | --- | --- |
| Timing only (start hour, 24 h recurrence, duration) | 0.78 | **0.90** |
| Signal shape only | 0.66 | 0.62 |
| Timing + shape | 0.73 | 0.82 |
| *Timing + shape, random folds (leaky)* | *0.91* | *0.96* |

- Signal shape is **country-specific**, so it doesn't transfer to an unseen country
- Random folds inflate AUC by up to 0.3: the model memorizes national styles

**Visual (from repo):** `results/figures/slides/ablation_auc.png` (random forest, with
country-resampled CIs). Use the chart *or* the table, not both.

Optional extra line (Michael's notebook, same LOCO setup): timing + a *cluster indicator*
reaches AUC 0.93 vs. 0.89 for timing alone. The difference's CI includes 0, so present it as
"clusters may add a little", not as a result.

**Speaker notes:** Best of logistic regression and random forest per cell (full table in
`results/supervised_report.md`). The country-scope timing CI is [0.75, 0.98] from resampling
countries. With only 46 labeled ordinary outages, intervals are wide.

---

## Slide 11: The timing signature holds across eras

- Trained on **2018–21** (Destination Unreachable, no signal data) → tested on **2022+**:
  **AUC 0.89** at country scope, with no 2022+ training data
- 43–47% of shutdowns start **04:00–08:00 local**, vs. 11–15% of ordinary outages
- 34–56% of shutdowns **recur at 24 h**, vs. 0% of ordinary outages

**Visual (from repo):** `results/figures/slides/timing_by_era.png`.

**Speaker notes:** This replicates the timing findings of *Destination Unreachable* and *Gaps
in the Record* on a new population, and shows the pattern is stable across the 2022 change
in IODA's measurement setup.

---

## Slide 12: Limitations

- **Few countries carry the country-level result:** without Iran / Iraq / Syria, cluster–label
  agreement drops to AMI ~0.07
- **Selection:** documented IODA outages + #KeepItOn, not all outages; ~79% of labels are shutdowns
- **Few negatives:** 46 labeled ordinary outages (2022+), so intervals are wide
- **Country concentration:** Iran / Iraq / Syria dominate shutdown labels
- **Invisible shutdowns:** mobile, throttling and app-level blocks barely show in BGP/AP
- Recurrence is measured among *documented* records, so it partly reflects documentation practice

---

## Slide 13: Takeaways and future work

- Outage signatures exist, but **per scope** and largely **per country's shutdown style**
- **Timing** is the most portable shutdown signal; signal shape describes *how*, not *whether*
- Future: more non-shutdown labels (IODA reports, Cloudflare Radar); telescope (IBR) drop
  features; region-level analysis; mobile-specific signals for "invisible" shutdowns
- **[TBD]** Candidate unlabeled shutdowns found by the clusters (Chad 2024-05-13, Niger
  2023-05-16/19): include only if verified. No #KeepItOn record matches them yet.

---

## Backup slides

- Full k-sweep tables and method comparison: `results/clustering_report.md`
- Dendrograms / profile heatmaps: `results/figures/dendrogram_shape_country.png`,
  `results/figures/profiles_shape_country.png`
- Scaling-artifact lesson: z-scoring a rare binary feature created a spurious cluster
- Telescope (IBR) coverage by scope (from the Nov 12 deck)
