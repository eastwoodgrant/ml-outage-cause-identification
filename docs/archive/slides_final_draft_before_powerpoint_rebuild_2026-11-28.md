# Recurring Signatures in Internet Outages

**Status:** current proposed presentation content and visual reference, revised November 28, 2026. Team review is pending. The existing PowerPoint and `scripts/12_build_deck.py` have **not** been rebuilt or modified.

**Team:** Michael Kolby and Grant Eastwood. **Presentation:** December 3, 2026. **Audience:** instructor and classmates. **Format:** two presenters, 15 main slides, approximately 15 minutes excluding questions and backups.

**Primary research question:** Can unsupervised learning identify recurring Internet outage signatures associated with underlying causes, and to what extent can network signal and temporal characteristics support outage cause inference?

**Narrative:** establish data and validation targets, discover and characterize signatures, test transfer to unseen countries, then assess selective suggestions and their limits. Binary shutdown modeling, KeepItOn matching and cross-era timing are complementary contributions.

**Version:** repository base commit `00d845112e357fb7d82c0b8492180a03c4dda35f`. Current specific-cause results use the corrected November 28 final evaluation, particularly `results/final_clustering_evaluation/evaluation.csv` and `selective_metrics.csv`. The comparative/final evaluation directories are currently local additions beyond that commit. Exact source hashes are in `results/figures/final_presentation_updated/source_hashes.json`; research input hashes are in the final evaluation manifest. Earlier binary and scope results retain their own cohorts and protocols.

**Historical copy:** [original Markdown before this revision](archive/slides_final_draft_before_2026-11-28_revision.md). The old deck remains a historical reference. Current claims are checked in [the presentation claim audit](../results/final_presentation_claim_audit.md).

**Visual style:** white background, Arial, near-black text and a restrained blue accent. BGP is blue, Active Probing orange. Signal-only/temporal-only/combined comparisons use consistent blue/orange/purple. Unknown labels are gray. Preserve image proportions. Figures are evidence, not decorative backgrounds. Maintain the existing team/course attribution. The revised Markdown embeds the actual images; visible slide content, notes and source records are separate below.

**Delivery plan:** the delivery-focus paragraphs provide the concise spoken outline. The longer reference notes and tables support preparation and questions; they are not a script to read in full. Keep the data walkthrough on slide 10 within its allotted time. Use backups only for questions. Presenter assignments are proposals for team review. The 900-second budget is an outline target and still needs a spoken rehearsal.

| Slide | Sequence | Presenter | Seconds |
| --- | --- | --- | ---: |
| 1 | Recurring Signatures in Internet Outages | Grant | 20 |
| 2 | Research motivation and objective | Grant | 55 |
| 3 | Dataset construction | Michael | 65 |
| 4 | Historical labels and data quality | Grant | 60 |
| 5 | Feature engineering | Michael | 60 |
| 6 | Comparative clustering methodology | Michael | 70 |
| 7 | Why geographic scope matters | Grant | 45 |
| 8 | Discovery of cause-associated outage groups | Michael | 65 |
| 9 | Recurring network signal signatures | Michael | 65 |
| 10 | Geographic variation and algorithmic consistency | Michael | 70 |
| 11 | Country-held-out cause evaluation | Grant | 85 |
| 12 | Why temporal characteristics matter | Grant | 55 |
| 13 | Selective cause suggestions | Michael | 80 |
| 14 | Research limitations | Grant | 60 |
| 15 | Conclusions and future research | Both | 45 |

**Total main-slide budget: 900 seconds (15:00).** Backups B1–B13 are outside this budget. The main talk integrates the data walkthrough and AI-use disclosure required in the original course brief.


---

## Slide 1: Recurring Signatures in Internet Outages

**Slide content**

**An unsupervised investigation of network measurement behavior and outage causes**

Michael Kolby and Grant Eastwood

VIP Fall 2026

December 3, 2026

**Visual**

No image. Minimal title slide.

**Speaker notes**

**Delivery focus:** Our project asks whether recurring network outage behavior can help us understand its causes. We will show the signatures we found, how they vary across countries, and what happens when we test cause suggestions on countries excluded from training.

**Reference detail:**

We ask whether recurring outage behavior can help us investigate why an Internet outage occurred. Our project joins Michael's historical measurement collection and signature analysis with Grant's labeling, geographic-scope and supervised timing comparisons. The final evaluation adds a controlled comparison of clustering algorithms and a careful test of provisional cause suggestions.

Introduce both presenters. Distinguish the broader cause question from the narrower shutdown-versus-other-outage comparison used in complementary experiments. Transition to the distinction between observing a disruption and establishing its cause.

**Sources**

- `docs/presentation_brief.md`
- `docs/handoff.md`
- `results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md`

**Suggested presentation time**

0:20. Presenter: Grant.


---

## Slide 2: Research motivation and objective

**Slide content**

- IODA measurements reveal disruptions; establishing their causes requires further investigation.
- Historical cause documentation is sparse and imbalanced.
- Can unsupervised learning identify recurring outage signatures associated with documented causes?
- How much do network signals and timing support cause inference?

**Visual**

No image. Keep the research question prominent.

**Speaker notes**

**Delivery focus:** IODA measurements tell us that connectivity changed, but understanding why requires investigation. We use unsupervised clustering to look for recurring patterns despite sparse labels. We then separate two questions: whether a cluster resembles documented causes, and whether that association supports cause suggestions on new observations.

**Reference detail:**

An outage is an observation at a documented entity and time window. BGP measures routing visibility, while Active Probing measures reachability. A reduction in one can occur without the same reduction in the other, which motivates studying their joint behavior. The human investigation supplies cause labels separately.

We use clustering to discover behavioral groups before interpreting them against existing labels. We then ask a harder question: whether those associations support provisional cause assignments in countries excluded from training. These are separate levels of evidence. A visually coherent group can be scientifically useful even when its cause predictions do not transfer.

The repository's literature notes discuss Destination Unreachable and Gaps in the Record as motivation for combining outage measurements with documentation and timing. We do not claim a new universal cause taxonomy or a literature-wide first. The next slide establishes the data available for this question.

**Sources**

- `NOTES.md`
- `results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md`
- `results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md`

**Suggested presentation time**

0:55. Presenter: Grant.


---

## Slide 3: Dataset construction

**Slide content**

- Historical documentation provides outage entities, UTC boundaries and human signal review.
- Entity resolution, core-field deduplication and cached measurement retrieval produce engineered records.
- A common complete-feature cohort supports every principal model comparison.
- KeepItOn contributes a separate binary shutdown validation target.

**Visual**

![Dataset funnel showing 7183 documented observations, 4915 engineered records, 632 country observations, 512 complete modeling observations and 71 confirmed causes](../results/figures/final_presentation_updated/dataset_funnel.png)

*Experimental data. These are nested subsets, ending with confirmed labels inside the final cohort; 71 is not a separate model-training cohort.*

**Speaker notes**

**Delivery focus:** The funnel separates our full data preparation work from the common modeling cohort. We began with 7,183 documented observations and produced 4,915 engineered records. Of 632 country-level observations, 512 have the required signals and timing. Every principal configuration uses those same 512 rows. Only 71 have a confirmed named cause, so labels are a limited evaluation resource.

**Reference detail:**

We start with 7,183 documented outage observations spanning 2018–2024. The current feature table contains 4,915 resolved, deduplicated observations from 2022 onward, including 632 country-level observations. Those 4,915 rows contain engineered fields and quality indicators; complete measurements and features are not available for every row.

The final common cohort requires all seven network features and valid timing. Of the country observations, 119 lack complete finite signal features and one additional observation lacks usable timing, leaving 512. All nine configurations use these same observations. We do not impute missing model inputs. Within that cohort, only 71 have explicitly confirmed named causes.

Retrieval uses documented UTC start and end times rather than assuming dashboard URL windows match event boundaries. BGP and Active Probing are the principal modeling signals. IBR collection and coverage diagnostics are earlier pipeline contributions, but IBR is not an input to the principal comparison. Earlier availability tests motivated the 2022+ signal cohort; we do not equate that empirical coverage boundary with IODA's founding date. Transition to the two different label systems.

**Sources**

- `data/raw/investigated_ioda/Investigated IODA outages - Combined.csv`
- `data/processed/IODA-outage-features.csv`
- `results/comparative_clustering/manifest.json`
- `results/comparative_clustering/excluded.csv`
- `docs/outage-feature-dataset.md`
- `docs/signal-collection.md`

**Suggested presentation time**

1:05. Presenter: Michael.


---

## Slide 4: Historical labels and data quality

**Slide content**

- Specific causes: **71 confirmed**, **441 without confirmed named causes**.
- Binary shutdown target: **92 positive**, **31 negative**, **389 unknown**.
- Strict KeepItOn matching supplements documentation while respecting documented contradictions.
- Unknown or unconfirmed causes remain unknown.

**Visual**

![Counts of the six confirmed causes and separate confirmed-cause and binary-label coverage among 512 observations](../results/figures/final_presentation_updated/label_coverage.png)

*Experimental data. Both coverage bars use 512 observations. Named-cause confirmation and a strict binary shutdown label are distinct targets.*

**Speaker notes**

**Delivery focus:** These are different validation targets. Specific-cause confirmation gives us 71 known examples and 441 unknowns. The binary shutdown target has 92 positives, 31 negatives and 389 unknowns. KeepItOn can support that binary target without confirming a specific cause. We use stricter matching and retain unknowns instead of treating them as negatives.

**Reference detail:**

The 71 confirmed named causes comprise 39 exams, 14 cable cuts, nine generic technical, four government ordered, three maintenance and two power outage observations. Confirmation requires an explicit Confirmed marker and a named cause. These are the six categories in the final cause-assignment evaluation.

The binary target combines documented shutdown causes with supported KeepItOn matches. The implementation first matches full-network KeepItOn records by country and a date window, then requires nationwide coverage and a record duration of at most 30 days for a strong match. A missing end does not automatically disqualify a match. Documented non-shutdown or conflict causes take precedence over a contradictory match. Negatives need a documented other-outage cause and no KeepItOn match.

The binary labels are operational validation labels, not 123 independent confirmations of specific causes. Their 92/31 split differs from the earlier supervised cohort's 95/31 split and the earlier all-scope cohort's 176/46 split. Backup B10 retains the matching audit and original denominators. Next we describe the inputs, which contain none of these labels.

**Sources**

- `results/comparative_clustering/cohort.csv`
- `results/final_clustering_evaluation/confirmed_cause_country_counts.csv`
- `scripts/03_build_episodes.py`
- `scripts/04_label_observations.py`
- `data/processed/observations_labeled.csv`

**Suggested presentation time**

1:00. Presenter: Grant.


---

## Slide 5: Feature engineering

**Slide content**

- **Signals: seven dimensions** describing relative drops, deepest sustained drops, run lengths and overlap.
- **Timing: four dimensions** describing cyclic start hour, daily recurrence and documented duration.
- **Combined: eleven dimensions** using the same observations.
- Normalize to pre-event baselines and standardize continuous model inputs.

**Visual**

![Conceptual BGP and Active Probing curves annotated with typical drop, deepest sustained drop, duration and overlap](../results/figures/final_presentation_updated/seven_feature_illustration.png)

*Conceptual illustration, not experimental measurements. Two typical drops, two deepest drops, two sustained durations and one overlap form the seven signal dimensions.*

**Speaker notes**

**Delivery focus:** The seven signal dimensions describe typical and deepest sustained losses, how long each signal remains depressed, and how much the losses overlap. The diagram is conceptual. Actual features use each entity's pre-event baseline. Timing adds cyclic local start hour, daily recurrence and total duration. Those last two can involve later information, which makes the timing experiments retrospective.

**Reference detail:**

Typical relative drop compares the event median with the pre-event median. Deepest sustained drop uses the lowest median in a contiguous 30-minute event window. Each signal also has its longest run below 80% of baseline. Overlap is the share of jointly observed ten-minute bins with both signals depressed among bins with either depressed. Missing samples break runs. The feature definitions retain observed zeros as numeric values.

BGP uses a 24-hour pre-event baseline and native five-minute samples. Active Probing uses seven days and native ten-minute samples. Features require positive baselines and their documented coverage checks. Signal duration inputs use log1p(minutes). Signed drops remain signed. Continuous inputs are standardized, with scaling fitted only on training countries in held-out experiments.

Timing uses sine and cosine of local integer start hour, a same-entity documented onset within 24±1 hours before or after the event, and log1p(documented duration in hours). Recurrence remains 0/1. Duration and recurrence are retrospective. Recovery and persistence exist in earlier alternative feature sets, but are absent from these seven signal dimensions. The diagram illustrates definitions without inventing an observed outage.

**Sources**

- `docs/outage-feature-dataset.md`
- `results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md`
- `notebooks/comparative_clustering/study.py`
- `notebooks/final_clustering_evaluation/final_study.py`
- `scripts/04_label_observations.py`

**Suggested presentation time**

1:00. Presenter: Michael.


---

## Slide 6: Comparative clustering methodology

**Slide content**

- All nine configurations use the same **512 country-level observations**.
- Eight clusters/components provide a common comparison point.
- Clustering fits without cause, shutdown or country identifiers as inputs.
- Separation, stability, label agreement and held-out assignment answer different questions.
- AI-assisted implementation supports reproducible outputs and explicit audits.

**Visual**

![Three algorithms crossed with seven signal, four temporal and eleven combined feature dimensions](../results/figures/final_presentation_updated/experiment_matrix.png)

*Methodological diagram of the saved experiments. Eight is a fixed comparison point, not an established number of outage causes.*

**Speaker notes**

**Delivery focus:** We compare Ward, complete linkage and GMM on signals, timing and their combination. Eight clusters or components keeps the comparison consistent; it is not an established number of causes. Labels do not enter clustering. We examine separation, stability, label association and then held-out cause assignment. Codex and Claude Code assisted implementation, but saved outputs and audit checks support the claims rather than AI-generated explanations.

**Reference detail:**

Ward linkage merges groups to minimize the increase in within-cluster squared variation. Complete linkage uses the maximum distance between group members. GMM fits Gaussian components with probabilistic membership, allowing a complementary view of cluster geometry. Its component probabilities are not cause probabilities. At fixed eight, the inherited GMM covariance is diagonal for signals and full for timing and combined inputs; held-out folds reselect covariance using training data only.

Silhouette and BetaCV describe separation in the transformed feature space. Higher silhouette and lower BetaCV are favorable diagnostics. Stability measures adjusted Rand agreement after refitting on five 80% subsamples. AMI measures chance-adjusted agreement with the known-label subset after fitting. None of these statistics is held-out cause accuracy. Backup B2 shows cut sweeps and model-selection limitations.

Michael used Codex for collection and processing code, notebooks, diagnostics, reproducibility checks and this presentation revision. Grant's recorded workflow used Claude Code for scripts, analyses, figures and documentation. We treat generated text and code as reviewable work. The latest research audit checks saved artifacts against data and hashes; it does not constitute human historical validation. The audit found consequential cause-mapping ties and an unresolved legacy GMM replay discrepancy, documented in backup B12. Transition to why the experimental scope matters.

**Sources**

- `results/final_clustering_evaluation/evaluation.csv`
- `results/comparative_clustering/model_summary.csv`
- `notebooks/final_clustering_evaluation/final_study.py`
- `results/final_clustering_evaluation/verification_checks.csv`
- `docs/presentation_brief.md`
- `docs/handoff.md`

**Suggested presentation time**

1:10. Presenter: Michael.


---

## Slide 7: Why geographic scope matters

**Slide content**

- Country, region and ASN observations describe different levels of disruption.
- Earlier country-only clusters had stronger agreement with binary shutdown labels than mixed scopes.
- That result motivated the final focus on country-level observations.
- The earlier comparison uses a different cohort and feature set.

**Visual**

![Earlier Ward AMI across cuts three through eight for 552 country observations versus 4098 mixed-scope observations](../results/figures/final_presentation_updated/earlier_scope_comparison.png)

*Earlier experimental data. Eleven signal-shape features; strict binary shutdown target. Country: 552 observations/126 known labels. Mixed: 4,098 observations/222 known labels.*

**Speaker notes**

**Delivery focus:** This is an earlier, separate experiment with eleven signal-shape features and a binary shutdown target. Country-only groups show stronger label agreement than mixed scopes across these cuts. The units and labels differ across scope, so this motivates our country focus without claiming that regional or ASN outages contain no useful structure.

**Reference detail:**

For the earlier eleven-feature Ward shape experiment, country AMI ranges from .138 to .195 across cuts three through eight, versus .034 to .046 for all scopes mixed. Those eleven features include persistence and recovery, which differ from the final seven-signal feature set. These are descriptive shutdown-label associations, not six-cause predictions, and the comparison was not rerun on the final 512 observations.

The shared-protocol Ward/11 versus complete/7 comparison separately uses 3,980 observations: 482 country, 802 region and 2,696 ASN. At its label-independent cuts, country shutdown AMI is .197 Ward and .309 complete, with country-bootstrap intervals crossing zero. Region and ASN have smaller labeled supports and do not justify strong negative conclusions about their potential.

The defensible point is that the unit of observation changes both measured behavior and label compatibility. Country-level labels align more directly with the nationwide shutdown documentation used here. The results motivate a focused study, not a universal claim that only country scope contains structure. We now examine the final country-level signal hierarchy.

**Sources**

- `results/clustering_report.md`
- `results/protocol_comparison.md`
- `scripts/05_cluster.py`
- `scripts/09_compare_protocols.py`

**Suggested presentation time**

0:45. Presenter: Grant.


---

## Slide 8: Discovery of cause-associated outage groups

**Slide content**

- Exam-associated branch: **54 observations**, with **22 confirmed exams** and **32 unknown causes**.
- Cable-associated branch: **225 observations**, with **11 cable cuts**, **3 other confirmed causes** and **211 unknown causes**.
- Exam membership is identical at the eight- and fourteen-cluster cuts.
- Known labels interpret branches after unsupervised fitting.

**Visual**

![Truncated complete-linkage seven-signal dendrogram showing the eight-cluster cut and candidate exam and cable branches](../results/figures/final_presentation_updated/complete_eight_cluster_tree.png)

*Experimental data from the saved tree. Leaves show cluster IDs and observation counts. Cause names mark candidate associations, including unknown members.*

**Speaker notes**

**Delivery focus:** The eight-cluster complete-linkage tree contains two interpretable candidate branches. The exam branch has 54 observations, but only 22 confirmed labels. The cable branch has 225 observations with only 14 confirmed labels, eleven of them cable cuts. We use existing labels to interpret these branches after fitting. The unknown members remain unknown, regardless of how recognizable the branch looks.

**Reference detail:**

The tree uses the seven signal dimensions across all 512 observations. The eight-cluster cut is a controlled comparison, not a label-optimized estimate of the number of causes. Branch interpretation uses existing confirmed labels after fitting. The descriptive selection rule requires at least three confirmed target cases and at least 70% purity among confirmed members, then favors the largest target count.

The exam branch captures 22 of 39 confirmed exams, with labels covering 22/54 members. All 22 labeled members are exams, but this does not verify the other 32. The cable branch captures 11 of 14 confirmed cable cuts. Only 14/225 members have a confirmed cause, so its apparent 11/14 purity describes a small, selectively documented subset.

At cut five, the corresponding branches contain 146 exam-associated and 308 cable-associated observations. At cut fourteen, the exam branch remains 54, while the cable branch contracts to 181 with eight confirmed cable cuts. Backup B6 shows those cuts. Branch selection and descriptive evaluation reuse known labels, so this slide establishes association rather than independent inference. Next, compare measurements for confirmed causes themselves.

**Sources**

- `results/final_clustering_evaluation/branch_characterization.csv`
- `results/final_clustering_evaluation/neighboring_cuts.csv`
- `results/comparative_clustering/models/complete_signal_tree.joblib`
- `results/final_clustering_evaluation/branch_definitions.csv`

**Suggested presentation time**

1:05. Presenter: Michael.


---

## Slide 9: Recurring network signal signatures

**Slide content**

- Confirmed exams often show substantial, simultaneous BGP and probing losses.
- Confirmed cable cuts show greater typical probing loss than BGP loss.
- Severity and recovery vary within both documented causes.

**Visual**

![Confirmed-cause BGP and Active Probing median profiles with interquartile shading and available observation counts](../results/figures/final_presentation_updated/confirmed_aggregate_traces.png)

*Experimental data. Lines are medians and shading is the interquartile range. Exam profiles use 39/39 confirmed observations; cable profiles use 13/14 after strict cached-baseline checks. Both use 0–130% signal scales.*

**Speaker notes**

**Delivery focus:** These are confirmed-cause profiles rather than profiles of entire unlabeled branches. Exams often show large simultaneous losses, whereas cable examples tend to lose more probing reachability than routing visibility. The shading shows variation. The cable trace count is thirteen of fourteen because of stricter visualization baseline checks. The next slide shows why a median alone misses important geographic differences.

**Reference detail:**

These profiles aggregate confirmed examples, not all members of a mostly unlabeled cluster. They align documented onset and use ten-minute bins without interpolation across missing bins. BGP normalization uses its 24-hour baseline; probing uses seven days. Strict visualization baseline checks leave 39 exam and 13 cable observations available throughout the plotted grid. The feature statistics below still use all 39 and 14 respectively, so plot availability and feature-cohort size must be distinguished.

| Confirmed-cause median | Exams (39) | Cable cuts (14) |
| --- | ---: | ---: |
| Typical relative BGP drop | 95.35% | 9.74% |
| Typical relative Active Probing drop | 96.66% | 19.46% |
| Longest sustained BGP drop | 210 min | 0 min |
| Longest sustained Active Probing drop | 210 min | 105 min |
| BGP–AP drop overlap | 1.0 | 0.0 |

Exam BGP drops have a wide IQR, 24.75–96.92%, so the median does not describe every exam outage. Zero cable BGP run length means the chosen below-80% run criterion was not met, not an absence of network impact. Different event durations mean aggregate recovery slopes do not represent a single incident's recovery. Greater probing loss with limited routing change is a plausible candidate signature, not proof of a particular physical mechanism.

**Sources**

- `results/final_clustering_evaluation/signature_feature_statistics.csv`
- `results/final_clustering_evaluation/aggregate_traces.csv`
- `results/final_clustering_evaluation/trace_baseline_coverage.csv`
- `docs/outage-feature-dataset.md`

**Suggested presentation time**

1:05. Presenter: Michael.


---

## Slide 10: Geographic variation and algorithmic consistency

**Slide content**

- Confirmed exams have different signal severity in Syria, Iraq and Tajikistan.
- Cable-cut examples show differing severity with a recurring cross-signal relationship.
- Signal-based branches overlap across Ward, complete linkage and GMM.
- Shared membership supports algorithmic consistency; cause validity still needs independent evidence.

**Visual**

![Distinct documented examination and cable-cut observations from Syria, Iraq, Tajikistan, Bolivia, Djibouti and Egypt](../results/figures/final_presentation_updated/geographic_examples.png)

*Experimental data. Each panel is a distinct documented event ID and date. Blue is BGP, orange is Active Probing; shading and dashed boundaries mark the documented interval. Panel scales are identical.*

**Speaker notes**

**Delivery focus:** Here is a short data walkthrough. In Iraq, routing remains partly visible while probing falls much further. Syria's example has a deeper routing loss, and Tajikistan shows another partial pattern. Cable examples below show probing losses with smaller BGP changes. The algorithmic groups overlap substantially, but the shared exam core is entirely Syrian. Similar memberships therefore support consistency, while country confounding remains.

**Reference detail:**

Use this as the short data walkthrough required in the course brief. Start with Iraq on 2023-06-01 (event 612072a4abaf-r3763). Identify the baseline, onset, different BGP/probing reductions and documented end. Compare with Syria on 2022-06-12 and Tajikistan on 2024-07-01. Then contrast Egypt on 2023-05-11, which has a smaller BGP decline than probing decline. These are existing confirmed labels; the plot does not generate a new cause or shutdown probability. Cached static figures avoid depending on a live API during the talk.

Actual signal-branch membership Jaccard is .931 exams/.662 cable cuts for Ward versus complete, .638/.635 for Ward versus GMM, and .685/.774 for complete versus GMM. Jaccard is the intersection divided by the union of event IDs. Backup B1 displays all six values clearly. The three-way exam intersection contains 37 observations, all from Syria, including 20 confirmed exams and 17 unknowns. Agreement therefore cannot resolve geography/cause confounding.

The examples prioritize different countries and documented dates. Those choices reduce obvious repetition but do not establish independent incidents. Madagascar's separate cable-cut example and the exact overlap analysis remain in backups B1 and B7. Hand over to Grant for the harder test: assigning provisional causes in unseen countries.

**Sources**

- `results/final_clustering_evaluation/trace_representatives.csv`
- `results/final_clustering_evaluation/aligned_signal_measurements.csv`
- `results/final_clustering_evaluation/membership_overlap.csv`
- `results/final_clustering_evaluation/shared_membership_geography.csv`
- `results/final_clustering_evaluation/shared_membership_causes.csv`
- `results/comparative_clustering/cohort.csv`

**Suggested presentation time**

1:10. Presenter: Michael.


---

## Slide 11: Country-held-out cause evaluation

**Slide content**

- Timing-only models outperform the tested signal-only and combined configurations.
- The training-majority reference achieves **54.9% accuracy**.
- Timing-only balanced accuracy is **35.4–41.4%**, revealing weaker minority-cause performance.
- These are retrospective assignments across six named causes.

**Visual**

![Corrected nine-configuration cause accuracy with majority baseline and timing-only balanced accuracy](../results/figures/final_presentation_updated/corrected_heldout_comparison.png)

*Experimental data. Accuracy denominator: 71 confirmed causes across 30 held-out countries. Abstentions count as errors. Balanced accuracy gives equal weight to the six causes.*

**Speaker notes**

**Delivery focus:** We now exclude the entire test country from scaling, clustering and cause mapping. These corrected results evaluate the same 71 confirmed causes. Timing-only accuracy is about seventy to seventy-five percent, above the fifty-five-percent majority baseline. Signals and the tested combinations perform worse. However, balanced accuracy is only about thirty-five to forty-one percent for timing, showing that strong overall performance does not extend equally across causes. These are retrospective assignments, and the final mapping abstains when the training labels tie.

**Reference detail:**

For each labeled country, exclude every observation from that country while fitting scaling, clustering and the cluster-to-cause mapping. Assign its observations by minimum incremental SSE for Ward, minimum maximum member distance for complete linkage, or GMM component posterior. Only training-confirmed labels establish provisional cluster majorities. Unsupported clusters and tied top cause counts abstain. The ordinary majority mapping does not use the stricter three-case/70% selective rule on slide 13.

| Algorithm | Signals | Timing | Combined |
| --- | ---: | ---: | ---: |
| Ward | 11.3% | 70.4% | 16.9% |
| Complete | 18.3% | 73.2% | 21.1% |
| GMM | 35.2% | 74.6% | 40.8% |

All percentages evaluate the same 71 confirmed causes. The protocol also assigns 212 unknown observations in those 30 countries, but they have no correctness labels. Overall accuracy benefits from the 39 exam examples. The balanced scores average recall over all six causes. Timing-only exam recall is 92.3–100%, but other categories have much smaller support. We do not infer that signals inherently harm inference; the tested combined feature geometries did not improve over timing alone.

Use only these corrected final results. Earlier arbitrary tie-breaking materially changed cause assignments, and some saved legacy GMM predictions do not reproduce under the available prior code/environment. The exact historical GMM run-state difference remains unresolved. Backup B12 documents both issues. Country-resampled intervals are conditional on stored predictions and cannot establish incident independence.

**Sources**

- `results/final_clustering_evaluation/evaluation.csv`
- `results/final_clustering_evaluation/heldout_predictions.csv`
- `results/final_clustering_evaluation/majority_baseline.csv`
- `results/final_clustering_evaluation/per_cause_metrics.csv`
- `results/final_clustering_evaluation/implementation_audit.csv`
- `results/final_clustering_evaluation/prior_prediction_reconciliation_summary.csv`

**Suggested presentation time**

1:25. Presenter: Grant.


---

## Slide 12: Why temporal characteristics matter

**Slide content**

- Signals describe measured technical behavior; timing adds schedule and duration context.
- Individual temporal additions can improve some signal-based partitions.
- Adding all dimensions together did not provide the best tested result.
- Earlier binary shutdown experiments provide complementary evidence for timing.

**Visual**

![Complete-linkage held-out accuracy for signals plus duration, start hour, recurrence, all timing, and temporal-only inputs](../results/figures/final_presentation_updated/complete_temporal_ablation.png)

*Experimental data. Same 512 modeling observations, eight clusters and 71 evaluated causes. These are accuracy comparisons, not AMI or binary ROC AUC.*

**Speaker notes**

**Delivery focus:** Adding timing information changes the clustering geometry. For complete linkage, duration and start hour each help relative to signals alone, but adding every dimension together is much worse than timing alone. That does not establish that network measurements are inherently harmful. Grant's earlier binary supervised experiments also favor timing, but their AUC scores use a different target and cohort, so we keep the evidence separate.

**Reference detail:**

Complete linkage obtains 18.3% accuracy with signals, 46.5% after adding documented duration, 52.1% after adding local start hour, 35.2% after adding recurrence, and 21.1% with all temporal dimensions. Timing alone gives 73.2%. Ward's additions are smaller and remain well below timing alone. These controlled feature-group comparisons are exploratory, not an optimized selection validated on an external test set.

A scheduled exam shutdown may have similar timing across countries even when its network implementation differs. That interpretation is consistent with these observations but does not prove a mechanism. Duration also partly duplicates AP run length: Spearman correlation .720. We preserve the existing features and do not conduct a feature-weight search. Duration and recurrence use retrospective information, so this experiment does not establish performance at alert onset.

Grant's earlier country-level binary random forest has ROC AUC .901 for timing, .620 for eleven signal-shape features and .824 for the fifteen-feature combination, on 126 strict labeled observations (95 positives/31 negatives). Backup B8 keeps its country-resampled intervals and denominators separate. Backup B9 retains cross-era timing transfer. These complement the unsupervised findings without turning binary AUC into six-cause accuracy.

**Sources**

- `results/final_clustering_evaluation/temporal_ablation.csv`
- `results/final_clustering_evaluation/evaluation.csv`
- `results/final_clustering_evaluation/duration_spearman_correlations.csv`
- `results/supervised_report.md`
- `results/timing_baseline_report.md`

**Suggested presentation time**

0:55. Presenter: Grant.


---

## Slide 13: Selective cause suggestions

**Slide content**

- Algorithms vote only for branches supported by confirmed training examples.
- Two-vote signal agreement flags **73 observations** for cable-cut investigation.
- Among confirmed flags: **6/7 correct**; among known cable cuts: **6/14 found**.
- The **66 unknown flags remain unvalidated**.

**Visual**

![Conceptual selective-inference workflow and actual cable-cut precision, recall and flagged composition](../results/figures/final_presentation_updated/selective_cable_review.png)

*Top: conceptual workflow. Bottom: experimental country-held-out signal-only results. Coverage denominator is 283 observations in 30 labeled countries. Undefined precision has no zero-height precision bar.*

**Speaker notes**

**Delivery focus:** Selective inference asks whether we can suggest a cause for a subset and abstain elsewhere. A vote requires a training-supported cause branch. At two-vote signal agreement, we flag 73 observations for cable-cut investigation. Six of seven confirmed flags are cable cuts, but the other 66 flags are unknown. We recover six of fourteen known cable cuts and miss eight. Requiring all three algorithms leaves no confirmed flags to evaluate, so precision becomes undefined. This is a way to prioritize review, not a validated detector.

**Reference detail:**

Each training-only candidate branch needs at least three confirmed target cases and at least 70% target purity among confirmed labels. Select by target count, then purity, then smallest cluster ID. After assigning held-out observations, compare at least one, at least two and all three algorithm votes. If both exam and cable suggestions pass the threshold, abstain on both. We compare all thresholds without selecting an independently validated optimum from these outcomes.

| Agreement | Precision among confirmed flags | Recall of 14 confirmed cable cuts | Total flags |
| --- | ---: | ---: | ---: |
| At least one algorithm | 9/13 = 69.2% | 9/14 = 64.3% | 102 |
| At least two algorithms | 6/7 = 85.7% | 6/14 = 42.9% | 73 |
| All three algorithms | Undefined (0 confirmed flags) | 0/14 = 0% | 25 |

Precision asks how many confirmed flags have the suggested cause. Recall asks how many known target examples we found. At two votes we find six cable cuts, miss eight, flag one other confirmed cause, and flag 66 unknowns. Country-bootstrap precision spans 50–100%. The observed 6/7 does not establish precision for those unknowns. With three votes, all 25 flags have unknown causes, so precision is undefined rather than zero.

The held-out coverage set contains 283 observations, including 71 confirmed and 212 unknowns, in countries with some confirmed cause labels. The remaining 229 observations have no evaluable cause holdout under this protocol. Signal-only exam suggestions transfer poorly despite descriptive branch purity. This is preliminary support for prioritizing investigation, not a validated cable-cut detection system.

**Sources**

- `results/final_clustering_evaluation/selective_metrics.csv`
- `results/final_clustering_evaluation/selective_observation_decisions.csv`
- `results/final_clustering_evaluation/heldout_predictions.csv`
- `notebooks/final_clustering_evaluation/final_study.py`

**Suggested presentation time**

1:20. Presenter: Michael.


---

## Slide 14: Research limitations

**Slide content**

- **441/512 observations (86.1%)** lack confirmed named causes.
- Confirmed labels cover **30/80 countries**, with one confirmed cause category per labeled country.
- Repeated observations and missing incident IDs limit independent validation.
- Timing is retrospective; unknown candidate causes need independent investigation.

**Visual**

![Confirmed cause counts by country showing exams concentrated in Iraq and Syria and only one cause category per labeled country](../results/figures/final_presentation_updated/country_cause_confounding.png)

*Experimental data. The 71 confirmed observations span 30 countries; 39 exams come from only Syria, Iraq and Tajikistan. Unknown observations are excluded from these country bars.*

**Speaker notes**

**Delivery focus:** Most of the cohort has no confirmed cause. The labels cover thirty of eighty countries, and no labeled country contains multiple confirmed cause types. Exams are especially concentrated in Syria and Iraq. Recurring records may also share incidents, while timing uses retrospective information. We therefore cannot separate every geographic explanation from a cause explanation or claim accuracy on the unknown majority.

**Reference detail:**

Syria supplies 21 confirmed exams, Iraq 17 and Tajikistan one. No labeled country supplies multiple confirmed cause categories. A recurring pattern can therefore reflect cause, geography, local implementation or documentation practice. Agreement across algorithms does not separate those explanations. Namibia's NA code is preserved as a country value, which matters when counting the 30 labeled countries.

Timing-only country-weighted accuracy is 47.7% Ward, 46.7% complete and 52.9% GMM, below the 70–75% observation-weighted scores. The known causes are selectively documented, and power outage/maintenance have only two/three examples. Unknowns are not negatives. Neither the broad bootstrap intervals nor perfect descriptive purity in a single country establish generalization.

Overlap and recurring exam seasons may represent related incidents. Country-day proxies help inspect repetition but do not verify incident independence. Local hour uses the first country timezone; 12 final observations have ambiguity flags. Duration and recurrence can use later information. Broader measurement limitations, including uneven IBR availability, remain pipeline considerations, but this study does not estimate a universal blind spot for every kind of shutdown.

**Sources**

- `results/comparative_clustering/cohort.csv`
- `results/final_clustering_evaluation/confirmed_cause_country_counts.csv`
- `results/final_clustering_evaluation/evaluation.csv`
- `results/final_clustering_evaluation/heldout_country_exclusion_sensitivity.csv`
- `results/comparative_clustering/manifest.json`

**Suggested presentation time**

1:00. Presenter: Grant.


---

## Slide 15: Conclusions and future research

**Slide content**

- Clustering reveals recurring candidate signatures associated with documented exams and cable cuts.
- Similar groups emerge across algorithms, with geographic limits on cause interpretation.
- Timing performs best in the tested retrospective cause-assignment comparisons.
- Selective signal agreement can prioritize historical investigation while preserving unknown labels.
- Next: independently validate frozen signatures across diverse countries and incidents.

**Visual**

No image. Close with the research conclusion and the proposed next-stage question.

**Speaker notes**

**Delivery focus:** We found recurring candidate outage signatures and measured their consistency across algorithms. Timing performs best for the retrospective cause-assignment tests, while selective signal agreement can suggest observations worth investigating. The next step is independent historical validation with frozen rules, diverse countries and incident-level separation. The method can guide an investigator's next question while documentary evidence establishes the cause.

**Reference detail:**

The primary contribution is a reproducible investigation of outage signatures, extending Michael's measurement and feature pipeline across hierarchical and mixture-based models. Grant's KeepItOn construction, scope comparisons and supervised timing work establish complementary evidence about what information supports investigation. Together, the work supports candidate hypotheses rather than reliable general-purpose attribution.

Proposed Spring 2027 problem: Can frozen, interpretable outage signatures prioritize independently confirmed causes across new countries and incident groups? Prioritize blinded historical review inside and outside promising clusters, multiple causes within countries, independent incident identifiers and a held-out external cohort. Consider additional measurement signals and regional/ASN scope only after strengthening validation. No new historical labeling is part of this presentation revision.

End with the practical implication: a future investigator could use the candidate groups to decide where to look next, while documentary evidence remains necessary to establish an outage cause. Invite questions using the backups.

**Sources**

- `results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md`
- `docs/handoff.md`

**Suggested presentation time**

0:45. Presenter: Both.


# Backup slides

Optional reference material for questions, excluded from the main talk.


---

## Slide B1: Exact cross-algorithm memberships

**Slide content**

- Jaccard compares actual event membership, not just median feature profiles.
- All three exam branches share 37 observations, including 20 confirmed exams.
- All 37 shared exam observations come from Syria.
- The three-way cable intersection has 129 observations but only three confirmed causes.

**Visual**

![Six signal-only pairwise Jaccard similarities for exam and cable-cut branches](../results/figures/final_presentation_updated/signal_membership_overlap.png)

*Experimental data. Corresponding branches are selected using confirmed labels after fitting. These overlaps do not provide independent historical confirmation.*

**Speaker notes**

The exact values are Ward/complete .931 and .662, Ward/GMM .638 and .635, and complete/GMM .685 and .774 for exams and cable cuts respectively. The cable three-way intersection includes two confirmed cable cuts, one other confirmed cause and 126 unknowns. Broad agreement can preserve a large heterogeneous group rather than increase target purity.

These signal comparisons have qualifying branches for all three algorithms. In broader combined-feature analyses, GMM has no qualifying cable branch under the evidence rule. A numerical zero from an absent branch must be described as unavailable branch evidence rather than a discovered disjoint cable cluster. Shared memberships and similar profiles are distinct from independently verified causes.

**Sources**

- `results/final_clustering_evaluation/membership_overlap.csv`
- `results/final_clustering_evaluation/shared_membership_causes.csv`
- `results/final_clustering_evaluation/shared_membership_geography.csv`
- `results/final_clustering_evaluation/branch_definitions.csv`

**Suggested presentation time**

1:00. Presenter: Michael. Optional backup.


---

## Slide B2: Cuts, internal metrics and model selection

**Slide content**

- Eight is a fixed comparison, supported by broader diagnostic sweeps.
- Hierarchical label-independent selection uses separation, cluster size and stability.
- GMM uses information criteria with convergence, occupancy, size and stability checks.
- Maximum-AMI cuts are exploratory because they use the evaluated labels.

**Visual**

![Saved comparative clustering metric curves across cluster or component counts](../results/comparative_clustering/figures/metric_curves.png)

*Experimental data. Different feature configurations define different distance geometries.*

![Internal and descriptive external scores for all nine fixed-eight configurations](../results/comparative_clustering/figures/eight_metric_heatmap.png)

*Experimental data. Cause AMI uses 71 confirmed labels; shutdown AMI uses 123 known binary labels. Neither is held-out accuracy.*

**Speaker notes**

The original comparison evaluates cuts/component counts two through twenty-four. Silhouette is larger for more separated partitions. BetaCV divides mean within-cluster pair distance by mean between-cluster pair distance. Stability is mean adjusted Rand agreement on five refitted 80% subsamples. AMI and ARI compare a fitted partition with the available labels after fitting.

Label-independent hierarchy selection prefers minimum cluster size 2% and stability at least .5, then maximizes silhouette. Fallbacks are explicitly recorded. GMM selection minimizes BIC among converged, occupied components with hard minimum size five and a stability preference. It relaxes stability when required. BIC comparisons belong within the same input space. Some label-independent choices produce very few broad clusters or a diagnostic fallback, which motivates the common eight view without claiming that eight is optimal.

For example, full-cohort signal-only selected cuts are two for both hierarchies; the selected GMM has nine components. These choices answer a label-independent geometry question. The report separately marks maximum-cause-AMI rows as exploratory. The final held-out study fixes eight and only repeats covariance selection on training countries.

**Sources**

- `results/comparative_clustering/all_scores.csv`
- `results/comparative_clustering/model_summary.csv`
- `results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md`
- `results/final_clustering_evaluation/evaluation.csv`

**Suggested presentation time**

1:30. Presenter: Michael. Optional backup.


---

## Slide B3: GMM covariance and membership confidence

**Slide content**

- GMM complements the hierarchical models with Gaussian components.
- Fixed-eight full-cohort covariance: diagonal for signals, full for timing and combined.
- High component confidence does not establish cause confidence.
- Confidence filtering does not consistently improve held-out cause accuracy.

**Visual**

![Saved GMM information criteria comparison across component counts and covariance forms](../results/comparative_clustering/figures/gmm_information_criteria.png)

*Experimental data. Compare information criteria within each feature configuration.*

![Saved GMM component membership uncertainty by feature configuration](../results/comparative_clustering/figures/gmm_uncertainty.png)

*Experimental data. Membership probabilities refer to components, not outage causes.*

**Speaker notes**

All principal GMM fits use eight components. In held-out evaluation, diagonal, tied and full covariance candidates are fit on training countries only and ranked by convergence, hard component-size preference and BIC. The final protocol uses seed 17, three initializations, maximum 400 iterations, tolerance .001 and regularization 1e-5.

At a .95 component-confidence threshold, signal-model accuracy falls from 35.2% on 71 confirmed observations to 21.2% on 52 retained observations. Timing changes from 74.6% on 71 to 76.9% on 65. Combined changes from 40.8% on 71 to 42.0% on 69. These are selected-subset accuracies, not matched-denominator performance gains or calibrated cause probabilities. The saved legacy GMM reproducibility issue remains separate from this newly executed final analysis.

**Sources**

- `results/comparative_clustering/gmm_scores.csv`
- `results/comparative_clustering/model_summary.csv`
- `results/comparative_clustering/gmm_uncertainty.csv`
- `results/final_clustering_evaluation/gmm_confidence_sensitivity.csv`
- `results/final_clustering_evaluation/heldout_predictions.csv`

**Suggested presentation time**

1:00. Presenter: Michael. Optional backup.


---

## Slide B4: Cause-specific performance and abstentions

**Slide content**

- Six-class metrics retain rare causes and abstentions.
- Favorable overall accuracy is dominated by the better-supported exams category.
- Precision, recall, F1 and support must be interpreted together.

**Visual**

![Final per-cause precision and recall for all nine configurations](../results/final_clustering_evaluation/figures/per_cause_performance.png)

*Experimental data. Supports: 39 exams, 14 cable cuts, nine technical, four government ordered, three maintenance, two power outage observations.*

![Final six-cause confusion matrices with an explicit abstention column](../results/final_clustering_evaluation/figures/confusion_matrices.png)

*Experimental data. Each configuration evaluates 71 confirmed observations. No unknown cause is used as a negative class.*

**Speaker notes**

The table below provides exact timing-only class metrics for the three algorithms. Full nine-configuration values are in per_cause_metrics.csv. Precision measures correct assignments among assignments to that category; recall measures the fraction of actual examples recovered. Macro precision/recall/F1 average over the six real categories. Balanced accuracy equals their mean recall. Abstain is a prediction column, not a seventh true cause.

| algorithm | cause | precision | recall | f1 | support | countries |
| --- | --- | --- | --- | --- | --- | --- |
| ward | exams | 0.837 | 0.923 | 0.878 | 39 | 3 |
| ward | cable-cut | 0.692 | 0.643 | 0.667 | 14 | 10 |
| ward | generic-technical | 0.625 | 0.556 | 0.588 | 9 | 9 |
| ward | government-ordered | 0.000 | 0.000 | 0.000 | 4 | 3 |
| ward | maintenance | 0.000 | 0.000 | 0.000 | 3 | 3 |
| ward | power-outage | 0.000 | 0.000 | 0.000 | 2 | 2 |
| complete | exams | 0.907 | 1.000 | 0.951 | 39 | 3 |
| complete | cable-cut | 0.750 | 0.429 | 0.545 | 14 | 10 |
| complete | generic-technical | 0.714 | 0.556 | 0.625 | 9 | 9 |
| complete | government-ordered | 0.667 | 0.500 | 0.571 | 4 | 3 |
| complete | maintenance | 0.000 | 0.000 | 0.000 | 3 | 3 |
| complete | power-outage | 0.000 | 0.000 | 0.000 | 2 | 2 |
| gmm | exams | 0.881 | 0.949 | 0.914 | 39 | 3 |
| gmm | cable-cut | 0.632 | 0.857 | 0.727 | 14 | 10 |
| gmm | generic-technical | 1.000 | 0.444 | 0.615 | 9 | 9 |
| gmm | government-ordered | 0.000 | 0.000 | 0.000 | 4 | 3 |
| gmm | maintenance | 0.000 | 0.000 | 0.000 | 3 | 3 |
| gmm | power-outage | 0.000 | 0.000 | 0.000 | 2 | 2 |

Power and maintenance estimates are based on two and three examples, so apparent successes or failures have little precision. The scope of a useful descriptive signature can differ from the scope of useful held-out inference. Avoid inferring a single best algorithm from one overall score.

**Sources**

- `results/final_clustering_evaluation/per_cause_metrics.csv`
- `results/final_clustering_evaluation/evaluation.csv`
- `results/final_clustering_evaluation/confusion_ward_signal.csv`
- `results/final_clustering_evaluation/confusion_ward_temporal.csv`
- `results/final_clustering_evaluation/confusion_ward_combined.csv`
- `results/final_clustering_evaluation/confusion_complete_signal.csv`
- `results/final_clustering_evaluation/confusion_complete_temporal.csv`
- `results/final_clustering_evaluation/confusion_complete_combined.csv`
- `results/final_clustering_evaluation/confusion_gmm_signal.csv`
- `results/final_clustering_evaluation/confusion_gmm_temporal.csv`
- `results/final_clustering_evaluation/confusion_gmm_combined.csv`

**Suggested presentation time**

1:30. Presenter: Grant. Optional backup.


---

## Slide B5: Detailed temporal ablation

**Slide content**

- Identical rows and eight clusters isolate each added temporal group.
- The two cyclic start-hour dimensions form one conceptual feature group.
- Duration partly overlaps information in sustained signal-drop length.
- Feature changes affect cluster geometry and branch preservation.

**Visual**

![Saved hierarchical temporal ablation comparing held-out accuracy and descriptive cause AMI](../results/final_clustering_evaluation/figures/temporal_ablation.png)

*Experimental data. Accuracy and AMI answer different questions. The table below retains both and the internal diagnostics.*

**Speaker notes**

| algorithm | configuration | silhouette | beta_cv | stability | cause_ami | shutdown_ami | accuracy | balanced_accuracy | macro_f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ward | signal | 0.329 | 0.328 | 0.596 | 0.384 | 0.217 | 0.113 | 0.088 | 0.094 |
| ward | duration | 0.294 | 0.400 | 0.654 | 0.406 | 0.257 | 0.211 | 0.191 | 0.149 |
| ward | start_hour | 0.238 | 0.504 | 0.505 | 0.444 | 0.307 | 0.155 | 0.130 | 0.116 |
| ward | recurrence | 0.293 | 0.372 | 0.651 | 0.359 | 0.213 | 0.141 | 0.118 | 0.121 |
| ward | combined | 0.213 | 0.541 | 0.522 | 0.409 | 0.231 | 0.169 | 0.128 | 0.116 |
| complete | signal | 0.353 | 0.368 | 0.566 | 0.444 | 0.212 | 0.183 | 0.190 | 0.184 |
| complete | duration | 0.230 | 0.471 | 0.392 | 0.497 | 0.291 | 0.465 | 0.291 | 0.315 |
| complete | start_hour | 0.147 | 0.560 | 0.442 | 0.365 | 0.231 | 0.521 | 0.249 | 0.268 |
| complete | recurrence | 0.331 | 0.385 | 0.552 | 0.362 | 0.213 | 0.352 | 0.241 | 0.216 |
| complete | combined | 0.179 | 0.575 | 0.553 | 0.376 | 0.182 | 0.211 | 0.192 | 0.240 |

Documented duration correlates with AP sustained-drop length at Spearman .720, and with BGP length at .303. This suggests redundancy, not proof of why a model changes. The earlier half-weight temporal-block experiment remains a sensitivity analysis, not a label-optimized weight search. All feature additions are retrospective. No GMM ablation or new model family was added in the final study.

**Sources**

- `results/final_clustering_evaluation/temporal_ablation.csv`
- `results/final_clustering_evaluation/ablation_branch_preservation.csv`
- `results/final_clustering_evaluation/duration_spearman_correlations.csv`
- `results/comparative_clustering/temporal_weight_sensitivity.csv`

**Suggested presentation time**

1:00. Presenter: Michael. Optional backup.


---

## Slide B6: Complete-linkage neighboring cuts

**Slide content**

- Five, eight and fourteen are prespecified views of the same saved hierarchy.
- Exam membership stays identical between cuts eight and fourteen.
- Finer cable cuts trade target capture against branch size.

**Visual**

![Saved complete-linkage signal dendrograms at cuts five, eight and fourteen](../results/final_clustering_evaluation/figures/signature_dendrograms.png)

*Experimental data. Cause names indicate candidate associations. Labels do not independently validate the branches selected using those labels.*

**Speaker notes**

| k | cause | total | confirmed | hits | intersection | union | jaccard |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | exams | 146 | 45 | 38 | 54 | 146 | 0.370 |
| 5 | cable-cut | 308 | 17 | 13 | 225 | 308 | 0.731 |
| 8 | exams | 54 | 22 | 22 | 54 | 54 | 1.000 |
| 8 | cable-cut | 225 | 14 | 11 | 225 | 225 | 1.000 |
| 14 | exams | 54 | 22 | 22 | 54 | 54 | 1.000 |
| 14 | cable-cut | 181 | 10 | 8 | 181 | 225 | 0.804 |

At five clusters, larger branches capture more labeled exams and cable cuts but include more other observations. The eight-cluster exam branch contains 54 observations and is unchanged at fourteen. The cable branch decreases from 308 to 225 to 181, with target counts thirteen, eleven and eight. Its confirmed target fraction is 13/17, 11/14 and 8/10 respectively. Do not call a label-favorable cut independently optimal.

**Sources**

- `results/final_clustering_evaluation/neighboring_cuts.csv`
- `results/final_clustering_evaluation/branch_characterization.csv`
- `results/comparative_clustering/models/complete_signal_tree.joblib`

**Suggested presentation time**

1:00. Presenter: Michael. Optional backup.


---

## Slide B7: Additional traces and label coverage

**Slide content**

- Confirmed examples, all branch members and outside observations have different denominators.
- Unknown branch members are not confirmed examples of the associated cause.
- Cached traces require a positive baseline and sufficient coverage.

**Visual**

![Distinct cable-cut observations from Bolivia, Djibouti, Egypt and Madagascar](../results/figures/final_presentation_updated/four_country_cable_examples.png)

*Experimental data. Distinct documented dates prioritize geographic diversity without establishing incident independence.*

![Full median and interquartile profiles for confirmed causes, all branch members and observations outside the branches, with time-varying counts](../results/final_clustering_evaluation/figures/aggregate_signal_traces.png)

*Experimental data. Lower panels show actual available counts. The large outside/branch profiles must not be read as verified cause profiles.*

**Speaker notes**

BGP and probing each pass the stricter cached baseline check for 508 of 512 observations. The normalized plots use 24-hour and seven-day pre-event medians respectively, at least 80% numeric baseline coverage, and complete native ten-minute bins. There is no interpolation across missing bins. The confirmed cable aggregates contain thirteen usable observations and the exam aggregates contain thirty-nine.

All plotted event panels share the same normalized signal scale. Outage-end boundaries are specific to each observation; onset-aligned aggregate medians combine different durations. Gradual aggregate recovery can result from that alignment rather than gradual recovery in every incident. The saved trace-representatives table provides event IDs for inspection.

**Sources**

- `results/final_clustering_evaluation/trace_baseline_coverage.csv`
- `results/final_clustering_evaluation/trace_representatives.csv`
- `results/final_clustering_evaluation/aggregate_traces.csv`
- `results/final_clustering_evaluation/aligned_signal_measurements.csv`

**Suggested presentation time**

1:00. Presenter: Michael. Optional backup.


---

## Slide B8: Complementary supervised shutdown comparison

**Slide content**

- Earlier binary target: shutdown versus other documented outage.
- Country cohort: **126 known labels**, comprising **95 positives/31 negatives**.
- Random-forest timing AUC exceeds the tested signal and combined alternatives.
- The eleven-feature shape set differs from the final seven-signal set.

**Visual**

![Earlier random-forest binary shutdown AUC for timing, signal shape and combined features with country-bootstrap intervals](../results/figures/final_presentation_updated/earlier_supervised_binary_auc.png)

*Earlier experimental data. Leave-one-country-out predictions; error bars resample countries. The denominator and binary target differ from the final six-cause evaluation.*

**Speaker notes**

For the same random forest, country-held-out AUC is .901 timing only, .620 signal shape only and .824 combined. The country-bootstrap intervals are [.754,.977], [.177,.810] and [.259,.971]. AUC measures binary ranking across positive/negative examples, not the fraction of six-cause assignments correct. These are results saved in supervised_report.md, not new model fits for this revision.

The original draft's cross-scope table combined the best values from logistic regression and random forest in different cells. We use a single explicitly named estimator here. The earlier all-scope population has 222 labels (176/46), while this country population has 126 (95/31) across 29 recorded countries. That historical country count uses its original imports and is not the final cohort's 30-country count. The final common cohort recomputes timing while preserving Namibia's NA code.

Random five-fold combined-feature RF AUC is .956 in the earlier country cohort versus .824 under country holdouts. This demonstrates sensitivity to the split protocol; it does not isolate a causal amount of country memorization. A separate older notebook's cluster-indicator improvement is omitted from principal claims because its protocol differs and its paired interval includes zero.

**Sources**

- `results/supervised_report.md`
- `scripts/06_supervised_baseline.py`
- `scripts/05_cluster.py`
- `docs/handoff.md`

**Suggested presentation time**

1:15. Presenter: Grant. Optional backup.


---

## Slide B9: Complementary cross-era timing evaluation

**Slide content**

- Earlier data support a timing-only comparison without historical measurement features.
- Logistic regression trains on 2018–2021 and tests on the later country cohort.
- Binary transfer AUC is **.885** on **126 later labels**.
- Temporal transfer does not establish performance in new countries or at alert onset.

**Visual**

![Earlier timing-only logistic regression AUC within 2018 through 2021 and transfer to the 2022 onward country cohort](../results/figures/final_presentation_updated/earlier_temporal_transfer.png)

*Earlier experimental data. Within-era LOCO uses 194 historical country labels (149/45); transfer trains on those historical labels and tests on 126 later country labels (95/31).*

**Speaker notes**

Destination Unreachable provides historical timing and documented causes for the earlier analysis. The saved timing report starts with 1,704 records, 1,581 with country code and usable positive-duration times, then applies the earlier population rules. Its historical country training cohort contains 194 labels (149 shutdown/45 outage) across 41 recorded countries. The country-held-out within-era logistic AUC is .890, while training on the historical cohort and testing later country labels gives .885. The analogous all-scope transfer is .727, so transfer is not universally equally strong.

These features are local-hour sine/cosine, documented recurrence and duration. The same countries can occur in both eras; this transfer experiment is not a country-held-out external test. The later test labels use strict KeepItOn/documentation rules, while the earlier labels derive from named historical causes. Label and documentation shifts limit comparability. The older claim of a universally stable mechanism is therefore replaced by a narrower result on these saved cohorts.

Timing distributions in the earlier all-scope report show early-morning and daily-recurring patterns, but those percentages use 219 historical and 222 later all-scope labels rather than the 194/126 country cohorts plotted here. They are not overlaid on this figure.

**Sources**

- `results/timing_baseline_report.md`
- `scripts/08_du_timing_baseline.py`
- `data/processed/du_2018_2021.csv`

**Suggested presentation time**

1:00. Presenter: Grant. Optional backup.


---

## Slide B10: KeepItOn matching audit

**Slide content**

- Among 4,915 engineered observations: **515 loose matches**, **165 strong matches**.
- Removed match categories: **338 subnational**, **12 nationwide records longer than 30 days**.
- Documentation overrides contradictory matched shutdown records.
- Strong matches are not the same count as final positive labels.

**Visual**

![Loose versus strong KeepItOn matching counts among 4915 engineered observations](../results/figures/final_presentation_updated/keepiton_match_audit.png)

*Experimental data from saved matching fields. The 350 removed match rows are a match-quality audit, not exclusions from the final 512-observation cohort.*

**Speaker notes**

The matching helper first filters to full-network KeepItOn records. An observation's UTC start day must lie from one day before KIO start through one day after a known KIO end, or two days after start when the end is absent. It prefers a nationwide match, then the nearest start, when windows overlap. This is more precise than the old draft's shorthand of an always-fixed −1/+2-day window.

The strong flag requires a nationwide match and a record not exceeding thirty days. Among the saved 515 matched rows, 338 are subnational and twelve additional nationwide rows exceed that duration. The remaining 165 are strong matches. Because documented shutdown causes can independently supply positives and documented contradictions can block matched positives, strong-match counts do not equal positive-label counts.

Before earlier clustering population filters, the 4,915-row labeled file has 202 binary positives and 66 negatives. The earlier all-scope analysis then has 176/46 among 4,098 rows, and the final common cohort has 92/31 among 512 rows. Named causes and binary labels have separate confirmation/coverage requirements. No source labels were changed in this revision.

**Sources**

- `data/processed/observations_labeled.csv`
- `data/processed/kio_2022_2025.csv`
- `scripts/03_build_episodes.py`
- `scripts/04_label_observations.py`
- `results/comparative_clustering/cohort.csv`

**Suggested presentation time**

1:00. Presenter: Grant. Optional backup.


---

## Slide B11: Geographic sensitivity and dependence

**Slide content**

- Labeled observations remain geographically concentrated.
- Rescoring stored predictions differs from refitting after country removal.
- Country weighting exposes a different balance of successes and failures.
- Country-day proxies cannot guarantee independent incidents.

**Visual**

![Final confirmed causes by country and unknown-label coverage](../results/final_clustering_evaluation/figures/confirmed_label_coverage.png)

*Experimental data. Thirty labeled countries occur among eighty countries in the final cohort. Namibia NA is preserved as a valid code.*

**Speaker notes**

Timing-only observation-weighted versus country-weighted accuracies are .704/.477 Ward, .732/.467 complete and .746/.529 GMM. Giving each country equal weight reduces the impact of repeated exams in Syria and Iraq. This is still an evaluation on selectively documented labels rather than a causal adjustment for geography.

In prior full-cohort refit sensitivities, removing Iran/Iraq/Syria reduces signal cause AMI from .384 to .136 Ward, .444 to .156 complete, and .325 to .045 GMM. These are descriptive refitted partitions. By contrast, heldout_country_exclusion_sensitivity.csv rescores stored genuine holdout predictions after excluding some countries. It is not an additional refit. The final cohort retains 25 later overlapping records and eight observations involved in repeated model vectors for explicit sensitivity analysis; neither count proves a set of independent duplicate incidents.

No labeled country has more than one confirmed cause class. Within-country label permutations cannot resolve that confounding because there is no within-country cause variation to permute. A future validation cohort needs multiple causes within countries and independent incident IDs.

**Sources**

- `results/final_clustering_evaluation/evaluation.csv`
- `results/final_clustering_evaluation/country_specific_performance.csv`
- `results/final_clustering_evaluation/heldout_country_exclusion_sensitivity.csv`
- `results/comparative_clustering/geographic_and_overlap_sensitivity.csv`
- `results/comparative_clustering/manifest.json`
- `results/final_clustering_evaluation/confirmed_cause_country_counts.csv`

**Suggested presentation time**

1:00. Presenter: Grant. Optional backup.


---

## Slide B12: AI use, implementation audit and corrected evaluation

**Slide content**

- Codex and Claude Code supported implementation, analysis, figures and documentation.
- Final cause mappings abstain on tied training majorities.
- An earlier GMM held-out replay discrepancy remains unresolved.
- Seven executed notebooks and 141 saved-artifact checks support the final results.

**Visual**

No data figure. Use the reconciliation table in the notes when discussing the audit.

**Speaker notes**

Grant's original deck and brief attribute script, testing and presentation support to Claude Code. Michael's Codex workflow covers measurement collection, feature diagnostics, clustering notebooks, final evaluation and this Markdown/figure preparation. AI assistance does not validate historical causes. Human team review of claims and source evidence remains necessary.

Earlier cluster-to-cause mappings broke tied counts by row order. One combined-Ward training cluster contained one exam, one cable cut and one generic technical example; its arbitrary assignment affected 21 Syrian test observations. The final implementation abstains when no unique training-majority cause exists. These results replace earlier held-out tables throughout the principal presentation.

| algorithm | configuration | observations | prior_accuracy | final_accuracy | changed_predictions |
| --- | --- | --- | --- | --- | --- |
| complete | combined | 71 | 0.225 | 0.211 | 8 |
| complete | signal | 71 | 0.197 | 0.183 | 26 |
| gmm | combined | 71 | 0.408 | 0.408 | 7 |
| gmm | signal | 71 | 0.465 | 0.352 | 38 |
| ward | combined | 71 | 0.634 | 0.169 | 41 |
| ward | signal | 71 | 0.141 | 0.113 | 12 |

The separate Iraq signal-GMM diagnostic reruns the current legacy code under its original majority rule, yet changes fourteen of seventeen saved predictions. The final implementation gives repeatable new predictions, but the precise earlier run-state/environment difference is unavailable. It is unresolved and not explained solely by tied majorities. New GMM and final held-out tables use the freshly executed outputs. Saved full-cohort GMM models reproduce their stored memberships.

The final research series has seven successfully executed notebooks, zero cell errors, and 141 saved-artifact checks, with source/input hashes recorded. Those checks establish internal consistency and preservation of inputs, not causal validity. Minor trace-array and plotting-variable failures were corrected and rerun in the research workflow. This presentation revision conducts no new fitting or historical labeling and preserves the PPTX/build script.

The modeling notebooks reproduce analyses from hashed feature inputs. The older handoff separately notes that the original feature-builder script referenced by the documentation is missing from the repository. It remains absent at presentation review, so complete end-to-end reconstruction of every source feature has not been demonstrated. Recover and version that builder before making that broader reproducibility claim.

**Sources**

- `results/final_clustering_evaluation/implementation_audit.csv`
- `results/final_clustering_evaluation/prior_prediction_reconciliation_summary.csv`
- `results/final_clustering_evaluation/legacy_gmm_IQ_fold_replay.csv`
- `results/final_clustering_evaluation/legacy_gmm_IQ_fold_diagnostics.csv`
- `results/final_clustering_evaluation/notebook_execution.csv`
- `results/final_clustering_evaluation/verification_checks.csv`
- `results/final_clustering_evaluation/manifest.json`
- `docs/presentation_brief.md`

**Suggested presentation time**

1:30. Presenter: Both. Optional backup.


---

## Slide B13: Future independent validation protocol

**Slide content**

- Freeze feature definitions, model configurations, branch rules and thresholds.
- Investigate unknown observations both inside and outside candidate groups.
- Blind historical review where possible and seek several causes within each country.
- Identify incidents independently and reserve an external country/incident test cohort.

**Visual**

No image. A concise protocol checklist is sufficient.

**Speaker notes**

Sample candidate and comparison observations across countries, including observations on which algorithms disagree. Reviewers should avoid seeing a model-suggested cause before examining historical sources when feasible. Record unsuccessful investigations as unknown rather than forcing a label. Separate multiple observations of one incident before evaluating the frozen rules on an external cohort.

Do not add current model suggestions back into ground truth. Estimate coverage and confirmation rates as well as precision among confirmed records, so selective documentation remains visible. More non-shutdown labels help the complementary binary task, while multiple named causes within countries address the broader cause question. Additional signals and finer scopes are later extensions after this validation foundation improves. This protocol is proposed and has not been executed.

**Sources**

- `results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md`
- `results/final_clustering_evaluation/unlabeled_candidates_for_future_review.csv`
- `docs/handoff.md`

**Suggested presentation time**

1:00. Presenter: Both. Optional backup.


---

## Team review decisions

- Confirm the presenter handoffs and rehearse the 15-minute main sequence, especially slides 10, 11 and 13.
- Decide whether a live demonstration is useful. The current plan uses cached traces on slide 10 and does not rely on Internet access or unverified probabilities.
- Approve the broader specific-cause framing while retaining the complementary shutdown work in notes and backups.
- Keep the legacy GMM replay limitation visible. Use only corrected final held-out results until the historical discrepancy is resolved. Recover and version the missing feature-builder script before claiming end-to-end feature reconstruction.
- Rebuild the PowerPoint and update its generation script only after the team reviews this Markdown.
