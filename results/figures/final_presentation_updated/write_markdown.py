"""Author the reviewable Markdown presentation. Source data and PPTX remain unchanged."""
from pathlib import Path
import sys,json,hashlib,re
import pandas as pd

R=Path(sys.argv[1]).resolve();F='results/final_clustering_evaluation/';C='results/comparative_clustering/'
P='results/figures/final_presentation_updated/'
def rd(p):return pd.read_csv(R/p,keep_default_na=False)
def mdtable(d,digits=3):
    def cell(v):
        if isinstance(v,float):return f'{v:.{digits}f}'
        return str(v).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(d.columns)+' |','| '+' | '.join(['---']*len(d.columns))+' |']+
        ['| '+' | '.join(cell(v) for v in row)+' |' for row in d.itertuples(index=False,name=None)])
def image(name,alt,caption):return f'![{alt}](../{P}{name})\n\n*{caption}*'
def existing(path,alt,caption):return f'![{alt}](../{path})\n\n*{caption}*'
slides=[]
def slide(number,title,content,visual,notes,sources,seconds,presenter,layout=''):
    slides.append(dict(number=str(number),title=title,content=content.strip(),visual=visual.strip(),
        notes=notes.strip(),sources=sources,seconds=seconds,presenter=presenter,layout=layout))

slide(1,'Recurring Signatures in Internet Outages',"""
**An unsupervised investigation of network measurement behavior and outage causes**

Michael Kolby and Grant Eastwood

VIP Fall 2026

December 3, 2026
""",'No image. Minimal title slide.',"""
We ask whether recurring outage behavior can help us investigate why an Internet outage occurred. Our project joins Michael's historical measurement collection and signature analysis with Grant's labeling, geographic-scope and supervised timing comparisons. The final evaluation adds a controlled comparison of clustering algorithms and a careful test of provisional cause suggestions.

Introduce both presenters. Distinguish the broader cause question from the narrower shutdown-versus-other-outage comparison used in complementary experiments. Transition to the distinction between observing a disruption and establishing its cause.
""",['docs/presentation_brief.md','docs/handoff.md',F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md'],20,'Grant')

slide(2,'Research motivation and objective',"""
- IODA measurements reveal disruptions; establishing their causes requires further investigation.
- Historical cause documentation is sparse and imbalanced.
- Can unsupervised learning identify recurring outage signatures associated with documented causes?
- How much do network signals and timing support cause inference?
""",'No image. Keep the research question prominent.',"""
An outage is an observation at a documented entity and time window. BGP measures routing visibility, while Active Probing measures reachability. A reduction in one can occur without the same reduction in the other, which motivates studying their joint behavior. The human investigation supplies cause labels separately.

We use clustering to discover behavioral groups before interpreting them against existing labels. We then ask a harder question: whether those associations support provisional cause assignments in countries excluded from training. These are separate levels of evidence. A visually coherent group can be scientifically useful even when its cause predictions do not transfer.

The repository's literature notes discuss Destination Unreachable and Gaps in the Record as motivation for combining outage measurements with documentation and timing. We do not claim a new universal cause taxonomy or a literature-wide first. The next slide establishes the data available for this question.
""",['NOTES.md',C+'COMPARATIVE_CLUSTERING_SUMMARY.md',F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md'],55,'Grant')

slide(3,'Dataset construction',"""
- Historical documentation provides outage entities, UTC boundaries and human signal review.
- Entity resolution, core-field deduplication and cached measurement retrieval produce engineered records.
- A common complete-feature cohort supports every principal model comparison.
- KeepItOn contributes a separate binary shutdown validation target.
""",image('dataset_funnel.png','Dataset funnel showing 7183 documented observations, 4915 engineered records, 632 country observations, 512 complete modeling observations and 71 confirmed causes',
'Experimental data. These are nested subsets, ending with confirmed labels inside the final cohort; 71 is not a separate model-training cohort.'),"""
We start with 7,183 documented outage observations spanning 2018–2024. The current feature table contains 4,915 resolved, deduplicated observations from 2022 onward, including 632 country-level observations. Those 4,915 rows contain engineered fields and quality indicators; complete measurements and features are not available for every row.

The final common cohort requires all seven network features and valid timing. Of the country observations, 119 lack complete finite signal features and one additional observation lacks usable timing, leaving 512. All nine configurations use these same observations. We do not impute missing model inputs. Within that cohort, only 71 have explicitly confirmed named causes.

Retrieval uses documented UTC start and end times rather than assuming dashboard URL windows match event boundaries. BGP and Active Probing are the principal modeling signals. IBR collection and coverage diagnostics are earlier pipeline contributions, but IBR is not an input to the principal comparison. Earlier availability tests motivated the 2022+ signal cohort; we do not equate that empirical coverage boundary with IODA's founding date. Transition to the two different label systems.
""",['data/raw/investigated_ioda/Investigated IODA outages - Combined.csv','data/processed/IODA-outage-features.csv',C+'manifest.json',C+'excluded.csv','docs/outage-feature-dataset.md','docs/signal-collection.md'],65,'Michael')

slide(4,'Historical labels and data quality',"""
- Specific causes: **71 confirmed**, **441 without confirmed named causes**.
- Binary shutdown target: **92 positive**, **31 negative**, **389 unknown**.
- Strict KeepItOn matching supplements documentation while respecting documented contradictions.
- Unknown or unconfirmed causes remain unknown.
""",image('label_coverage.png','Counts of the six confirmed causes and separate confirmed-cause and binary-label coverage among 512 observations',
'Experimental data. Both coverage bars use 512 observations. Named-cause confirmation and a strict binary shutdown label are distinct targets.'),"""
The 71 confirmed named causes comprise 39 exams, 14 cable cuts, nine generic technical, four government ordered, three maintenance and two power outage observations. Confirmation requires an explicit Confirmed marker and a named cause. These are the six categories in the final cause-assignment evaluation.

The binary target combines documented shutdown causes with supported KeepItOn matches. The implementation first matches full-network KeepItOn records by country and a date window, then requires nationwide coverage and a record duration of at most 30 days for a strong match. A missing end does not automatically disqualify a match. Documented non-shutdown or conflict causes take precedence over a contradictory match. Negatives need a documented other-outage cause and no KeepItOn match.

The binary labels are operational validation labels, not 123 independent confirmations of specific causes. Their 92/31 split differs from the earlier supervised cohort's 95/31 split and the earlier all-scope cohort's 176/46 split. Backup B10 retains the matching audit and original denominators. Next we describe the inputs, which contain none of these labels.
""",[C+'cohort.csv',F+'confirmed_cause_country_counts.csv','scripts/03_build_episodes.py','scripts/04_label_observations.py','data/processed/observations_labeled.csv'],60,'Grant')

slide(5,'Feature engineering',"""
- **Signals: seven dimensions** describing relative drops, deepest sustained drops, run lengths and overlap.
- **Timing: four dimensions** describing cyclic start hour, daily recurrence and documented duration.
- **Combined: eleven dimensions** using the same observations.
- Normalize to pre-event baselines and standardize continuous model inputs.
""",image('seven_feature_illustration.png','Conceptual BGP and Active Probing curves annotated with typical drop, deepest sustained drop, duration and overlap',
'Conceptual illustration, not experimental measurements. Two typical drops, two deepest drops, two sustained durations and one overlap form the seven signal dimensions.'),"""
Typical relative drop compares the event median with the pre-event median. Deepest sustained drop uses the lowest median in a contiguous 30-minute event window. Each signal also has its longest run below 80% of baseline. Overlap is the share of jointly observed ten-minute bins with both signals depressed among bins with either depressed. Missing samples break runs. The feature definitions retain observed zeros as numeric values.

BGP uses a 24-hour pre-event baseline and native five-minute samples. Active Probing uses seven days and native ten-minute samples. Features require positive baselines and their documented coverage checks. Signal duration inputs use log1p(minutes). Signed drops remain signed. Continuous inputs are standardized, with scaling fitted only on training countries in held-out experiments.

Timing uses sine and cosine of local integer start hour, a same-entity documented onset within 24±1 hours before or after the event, and log1p(documented duration in hours). Recurrence remains 0/1. Duration and recurrence are retrospective. Recovery and persistence exist in earlier alternative feature sets, but are absent from these seven signal dimensions. The diagram illustrates definitions without inventing an observed outage.
""",['docs/outage-feature-dataset.md',C+'COMPARATIVE_CLUSTERING_SUMMARY.md','notebooks/comparative_clustering/study.py','notebooks/final_clustering_evaluation/final_study.py','scripts/04_label_observations.py'],60,'Michael')

slide(6,'Comparative clustering methodology',"""
- All nine configurations use the same **512 country-level observations**.
- Eight clusters/components provide a common comparison point.
- Clustering fits without cause, shutdown or country identifiers as inputs.
- Separation, stability, label agreement and held-out assignment answer different questions.
- AI-assisted implementation supports reproducible outputs and explicit audits.
""",image('experiment_matrix.png','Three algorithms crossed with seven signal, four temporal and eleven combined feature dimensions',
'Methodological diagram of the saved experiments. Eight is a fixed comparison point, not an established number of outage causes.'),"""
Ward linkage merges groups to minimize the increase in within-cluster squared variation. Complete linkage uses the maximum distance between group members. GMM fits Gaussian components with probabilistic membership, allowing a complementary view of cluster geometry. Its component probabilities are not cause probabilities. At fixed eight, the inherited GMM covariance is diagonal for signals and full for timing and combined inputs; held-out folds reselect covariance using training data only.

Silhouette and BetaCV describe separation in the transformed feature space. Higher silhouette and lower BetaCV are favorable diagnostics. Stability measures adjusted Rand agreement after refitting on five 80% subsamples. AMI measures chance-adjusted agreement with the known-label subset after fitting. None of these statistics is held-out cause accuracy. Backup B2 shows cut sweeps and model-selection limitations.

Michael used Codex for collection and processing code, notebooks, diagnostics, reproducibility checks and this presentation revision. Grant's recorded workflow used Claude Code for scripts, analyses, figures and documentation. We treat generated text and code as reviewable work. The latest research audit checks saved artifacts against data and hashes; it does not constitute human historical validation. The audit found consequential cause-mapping ties and an unresolved legacy GMM replay discrepancy, documented in backup B12. Transition to why the experimental scope matters.
""",[F+'evaluation.csv',C+'model_summary.csv','notebooks/final_clustering_evaluation/final_study.py',F+'verification_checks.csv','docs/presentation_brief.md','docs/handoff.md'],70,'Michael')

slide(7,'Why geographic scope matters',"""
- Country, region and ASN observations describe different levels of disruption.
- Earlier country-only clusters had stronger agreement with binary shutdown labels than mixed scopes.
- That result motivated the final focus on country-level observations.
- The earlier comparison uses a different cohort and feature set.
""",image('earlier_scope_comparison.png','Earlier Ward AMI across cuts three through eight for 552 country observations versus 4098 mixed-scope observations',
'Earlier experimental data. Eleven signal-shape features; strict binary shutdown target. Country: 552 observations/126 known labels. Mixed: 4,098 observations/222 known labels.'),"""
For the earlier eleven-feature Ward shape experiment, country AMI ranges from .138 to .195 across cuts three through eight, versus .034 to .046 for all scopes mixed. Those eleven features include persistence and recovery, which differ from the final seven-signal feature set. These are descriptive shutdown-label associations, not six-cause predictions, and the comparison was not rerun on the final 512 observations.

The shared-protocol Ward/11 versus complete/7 comparison separately uses 3,980 observations: 482 country, 802 region and 2,696 ASN. At its label-independent cuts, country shutdown AMI is .197 Ward and .309 complete, with country-bootstrap intervals crossing zero. Region and ASN have smaller labeled supports and do not justify strong negative conclusions about their potential.

The defensible point is that the unit of observation changes both measured behavior and label compatibility. Country-level labels align more directly with the nationwide shutdown documentation used here. The results motivate a focused study, not a universal claim that only country scope contains structure. We now examine the final country-level signal hierarchy.
""",['results/clustering_report.md','results/protocol_comparison.md','scripts/05_cluster.py','scripts/09_compare_protocols.py'],45,'Grant')

slide(8,'Discovery of cause-associated outage groups',"""
- Exam-associated branch: **54 observations**, with **22 confirmed exams** and **32 unknown causes**.
- Cable-associated branch: **225 observations**, with **11 cable cuts**, **3 other confirmed causes** and **211 unknown causes**.
- Exam membership is identical at the eight- and fourteen-cluster cuts.
- Known labels interpret branches after unsupervised fitting.
""",image('complete_eight_cluster_tree.png','Truncated complete-linkage seven-signal dendrogram showing the eight-cluster cut and candidate exam and cable branches',
'Experimental data from the saved tree. Leaves show cluster IDs and observation counts. Cause names mark candidate associations, including unknown members.'),"""
The tree uses the seven signal dimensions across all 512 observations. The eight-cluster cut is a controlled comparison, not a label-optimized estimate of the number of causes. Branch interpretation uses existing confirmed labels after fitting. The descriptive selection rule requires at least three confirmed target cases and at least 70% purity among confirmed members, then favors the largest target count.

The exam branch captures 22 of 39 confirmed exams, with labels covering 22/54 members. All 22 labeled members are exams, but this does not verify the other 32. The cable branch captures 11 of 14 confirmed cable cuts. Only 14/225 members have a confirmed cause, so its apparent 11/14 purity describes a small, selectively documented subset.

At cut five, the corresponding branches contain 146 exam-associated and 308 cable-associated observations. At cut fourteen, the exam branch remains 54, while the cable branch contracts to 181 with eight confirmed cable cuts. Backup B6 shows those cuts. Branch selection and descriptive evaluation reuse known labels, so this slide establishes association rather than independent inference. Next, compare measurements for confirmed causes themselves.
""",[F+'branch_characterization.csv',F+'neighboring_cuts.csv',C+'models/complete_signal_tree.joblib',F+'branch_definitions.csv'],65,'Michael')

slide(9,'Recurring network signal signatures',"""
- Confirmed exams often show substantial, simultaneous BGP and probing losses.
- Confirmed cable cuts show greater typical probing loss than BGP loss.
- Severity and recovery vary within both documented causes.
""",image('confirmed_aggregate_traces.png','Confirmed-cause BGP and Active Probing median profiles with interquartile shading and available observation counts',
'Experimental data. Lines are medians and shading is the interquartile range. Exam profiles use 39/39 confirmed observations; cable profiles use 13/14 after strict cached-baseline checks. Both use 0–130% signal scales.'),"""
These profiles aggregate confirmed examples, not all members of a mostly unlabeled cluster. They align documented onset and use ten-minute bins without interpolation across missing bins. BGP normalization uses its 24-hour baseline; probing uses seven days. Strict visualization baseline checks leave 39 exam and 13 cable observations available throughout the plotted grid. The feature statistics below still use all 39 and 14 respectively, so plot availability and feature-cohort size must be distinguished.

| Confirmed-cause median | Exams (39) | Cable cuts (14) |
| --- | ---: | ---: |
| Typical relative BGP drop | 95.35% | 9.74% |
| Typical relative Active Probing drop | 96.66% | 19.46% |
| Longest sustained BGP drop | 210 min | 0 min |
| Longest sustained Active Probing drop | 210 min | 105 min |
| BGP–AP drop overlap | 1.0 | 0.0 |

Exam BGP drops have a wide IQR, 24.75–96.92%, so the median does not describe every exam outage. Zero cable BGP run length means the chosen below-80% run criterion was not met, not an absence of network impact. Different event durations mean aggregate recovery slopes do not represent a single incident's recovery. Greater probing loss with limited routing change is a plausible candidate signature, not proof of a particular physical mechanism.
""",[F+'signature_feature_statistics.csv',F+'aggregate_traces.csv',F+'trace_baseline_coverage.csv','docs/outage-feature-dataset.md'],65,'Michael')

slide(10,'Geographic variation and algorithmic consistency',"""
- Confirmed exams have different signal severity in Syria, Iraq and Tajikistan.
- Cable-cut examples show differing severity with a recurring cross-signal relationship.
- Signal-based branches overlap across Ward, complete linkage and GMM.
- Shared membership supports algorithmic consistency; cause validity still needs independent evidence.
""",image('geographic_examples.png','Distinct documented examination and cable-cut observations from Syria, Iraq, Tajikistan, Bolivia, Djibouti and Egypt',
'Experimental data. Each panel is a distinct documented event ID and date. Blue is BGP, orange is Active Probing; shading and dashed boundaries mark the documented interval. Panel scales are identical.'),"""
Use this as the short data walkthrough required in the course brief. Start with Iraq on 2023-06-01 (event 612072a4abaf-r3763). Identify the baseline, onset, different BGP/probing reductions and documented end. Compare with Syria on 2022-06-12 and Tajikistan on 2024-07-01. Then contrast Egypt on 2023-05-11, which has a smaller BGP decline than probing decline. These are existing confirmed labels; the plot does not generate a new cause or shutdown probability. Cached static figures avoid depending on a live API during the talk.

Actual signal-branch membership Jaccard is .931 exams/.662 cable cuts for Ward versus complete, .638/.635 for Ward versus GMM, and .685/.774 for complete versus GMM. Jaccard is the intersection divided by the union of event IDs. Backup B1 displays all six values clearly. The three-way exam intersection contains 37 observations, all from Syria, including 20 confirmed exams and 17 unknowns. Agreement therefore cannot resolve geography/cause confounding.

The examples prioritize different countries and documented dates. Those choices reduce obvious repetition but do not establish independent incidents. Madagascar's separate cable-cut example and the exact overlap analysis remain in backups B1 and B7. Hand over to Grant for the harder test: assigning provisional causes in unseen countries.
""",[F+'trace_representatives.csv',F+'aligned_signal_measurements.csv',F+'membership_overlap.csv',F+'shared_membership_geography.csv',F+'shared_membership_causes.csv',C+'cohort.csv'],70,'Michael')

slide(11,'Country-held-out cause evaluation',"""
- Timing-only models outperform the tested signal-only and combined configurations.
- The training-majority reference achieves **54.9% accuracy**.
- Timing-only balanced accuracy is **35.4–41.4%**, revealing weaker minority-cause performance.
- These are retrospective assignments across six named causes.
""",image('corrected_heldout_comparison.png','Corrected nine-configuration cause accuracy with majority baseline and timing-only balanced accuracy',
'Experimental data. Accuracy denominator: 71 confirmed causes across 30 held-out countries. Abstentions count as errors. Balanced accuracy gives equal weight to the six causes.'),"""
For each labeled country, exclude every observation from that country while fitting scaling, clustering and the cluster-to-cause mapping. Assign its observations by minimum incremental SSE for Ward, minimum maximum member distance for complete linkage, or GMM component posterior. Only training-confirmed labels establish provisional cluster majorities. Unsupported clusters and tied top cause counts abstain. The ordinary majority mapping does not use the stricter three-case/70% selective rule on slide 13.

| Algorithm | Signals | Timing | Combined |
| --- | ---: | ---: | ---: |
| Ward | 11.3% | 70.4% | 16.9% |
| Complete | 18.3% | 73.2% | 21.1% |
| GMM | 35.2% | 74.6% | 40.8% |

All percentages evaluate the same 71 confirmed causes. The protocol also assigns 212 unknown observations in those 30 countries, but they have no correctness labels. Overall accuracy benefits from the 39 exam examples. The balanced scores average recall over all six causes. Timing-only exam recall is 92.3–100%, but other categories have much smaller support. We do not infer that signals inherently harm inference; the tested combined feature geometries did not improve over timing alone.

Use only these corrected final results. Earlier arbitrary tie-breaking materially changed cause assignments, and some saved legacy GMM predictions do not reproduce under the available prior code/environment. The exact historical GMM run-state difference remains unresolved. Backup B12 documents both issues. Country-resampled intervals are conditional on stored predictions and cannot establish incident independence.
""",[F+'evaluation.csv',F+'heldout_predictions.csv',F+'majority_baseline.csv',F+'per_cause_metrics.csv',F+'implementation_audit.csv',F+'prior_prediction_reconciliation_summary.csv'],85,'Grant')

slide(12,'Why temporal characteristics matter',"""
- Signals describe measured technical behavior; timing adds schedule and duration context.
- Individual temporal additions can improve some signal-based partitions.
- Adding all dimensions together did not provide the best tested result.
- Earlier binary shutdown experiments provide complementary evidence for timing.
""",image('complete_temporal_ablation.png','Complete-linkage held-out accuracy for signals plus duration, start hour, recurrence, all timing, and temporal-only inputs',
'Experimental data. Same 512 modeling observations, eight clusters and 71 evaluated causes. These are accuracy comparisons, not AMI or binary ROC AUC.'),"""
Complete linkage obtains 18.3% accuracy with signals, 46.5% after adding documented duration, 52.1% after adding local start hour, 35.2% after adding recurrence, and 21.1% with all temporal dimensions. Timing alone gives 73.2%. Ward's additions are smaller and remain well below timing alone. These controlled feature-group comparisons are exploratory, not an optimized selection validated on an external test set.

A scheduled exam shutdown may have similar timing across countries even when its network implementation differs. That interpretation is consistent with these observations but does not prove a mechanism. Duration also partly duplicates AP run length: Spearman correlation .720. We preserve the existing features and do not conduct a feature-weight search. Duration and recurrence use retrospective information, so this experiment does not establish performance at alert onset.

Grant's earlier country-level binary random forest has ROC AUC .901 for timing, .620 for eleven signal-shape features and .824 for the fifteen-feature combination, on 126 strict labeled observations (95 positives/31 negatives). Backup B8 keeps its country-resampled intervals and denominators separate. Backup B9 retains cross-era timing transfer. These complement the unsupervised findings without turning binary AUC into six-cause accuracy.
""",[F+'temporal_ablation.csv',F+'evaluation.csv',F+'duration_spearman_correlations.csv','results/supervised_report.md','results/timing_baseline_report.md'],55,'Grant')

slide(13,'Selective cause suggestions',"""
- Algorithms vote only for branches supported by confirmed training examples.
- Two-vote signal agreement flags **73 observations** for cable-cut investigation.
- Among confirmed flags: **6/7 correct**; among known cable cuts: **6/14 found**.
- The **66 unknown flags remain unvalidated**.
""",image('selective_cable_review.png','Conceptual selective-inference workflow and actual cable-cut precision, recall and flagged composition',
'Top: conceptual workflow. Bottom: experimental country-held-out signal-only results. Coverage denominator is 283 observations in 30 labeled countries. Undefined precision has no zero-height precision bar.'),"""
Each training-only candidate branch needs at least three confirmed target cases and at least 70% target purity among confirmed labels. Select by target count, then purity, then smallest cluster ID. After assigning held-out observations, compare at least one, at least two and all three algorithm votes. If both exam and cable suggestions pass the threshold, abstain on both. We compare all thresholds without selecting an independently validated optimum from these outcomes.

| Agreement | Precision among confirmed flags | Recall of 14 confirmed cable cuts | Total flags |
| --- | ---: | ---: | ---: |
| At least one algorithm | 9/13 = 69.2% | 9/14 = 64.3% | 102 |
| At least two algorithms | 6/7 = 85.7% | 6/14 = 42.9% | 73 |
| All three algorithms | Undefined (0 confirmed flags) | 0/14 = 0% | 25 |

Precision asks how many confirmed flags have the suggested cause. Recall asks how many known target examples we found. At two votes we find six cable cuts, miss eight, flag one other confirmed cause, and flag 66 unknowns. Country-bootstrap precision spans 50–100%. The observed 6/7 does not establish precision for those unknowns. With three votes, all 25 flags have unknown causes, so precision is undefined rather than zero.

The held-out coverage set contains 283 observations, including 71 confirmed and 212 unknowns, in countries with some confirmed cause labels. The remaining 229 observations have no evaluable cause holdout under this protocol. Signal-only exam suggestions transfer poorly despite descriptive branch purity. This is preliminary support for prioritizing investigation, not a validated cable-cut detection system.
""",[F+'selective_metrics.csv',F+'selective_observation_decisions.csv',F+'heldout_predictions.csv','notebooks/final_clustering_evaluation/final_study.py'],80,'Michael')

slide(14,'Research limitations',"""
- **441/512 observations (86.1%)** lack confirmed named causes.
- Confirmed labels cover **30/80 countries**, with one confirmed cause category per labeled country.
- Repeated observations and missing incident IDs limit independent validation.
- Timing is retrospective; unknown candidate causes need independent investigation.
""",image('country_cause_confounding.png','Confirmed cause counts by country showing exams concentrated in Iraq and Syria and only one cause category per labeled country',
'Experimental data. The 71 confirmed observations span 30 countries; 39 exams come from only Syria, Iraq and Tajikistan. Unknown observations are excluded from these country bars.'),"""
Syria supplies 21 confirmed exams, Iraq 17 and Tajikistan one. No labeled country supplies multiple confirmed cause categories. A recurring pattern can therefore reflect cause, geography, local implementation or documentation practice. Agreement across algorithms does not separate those explanations. Namibia's NA code is preserved as a country value, which matters when counting the 30 labeled countries.

Timing-only country-weighted accuracy is 47.7% Ward, 46.7% complete and 52.9% GMM, below the 70–75% observation-weighted scores. The known causes are selectively documented, and power outage/maintenance have only two/three examples. Unknowns are not negatives. Neither the broad bootstrap intervals nor perfect descriptive purity in a single country establish generalization.

Overlap and recurring exam seasons may represent related incidents. Country-day proxies help inspect repetition but do not verify incident independence. Local hour uses the first country timezone; 12 final observations have ambiguity flags. Duration and recurrence can use later information. Broader measurement limitations, including uneven IBR availability, remain pipeline considerations, but this study does not estimate a universal blind spot for every kind of shutdown.
""",[C+'cohort.csv',F+'confirmed_cause_country_counts.csv',F+'evaluation.csv',F+'heldout_country_exclusion_sensitivity.csv',C+'manifest.json'],60,'Grant')

slide(15,'Conclusions and future research',"""
- Clustering reveals recurring candidate signatures associated with documented exams and cable cuts.
- Similar groups emerge across algorithms, with geographic limits on cause interpretation.
- Timing performs best in the tested retrospective cause-assignment comparisons.
- Selective signal agreement can prioritize historical investigation while preserving unknown labels.
- Next: independently validate frozen signatures across diverse countries and incidents.
""",'No image. Close with the research conclusion and the proposed next-stage question.',"""
The primary contribution is a reproducible investigation of outage signatures, extending Michael's measurement and feature pipeline across hierarchical and mixture-based models. Grant's KeepItOn construction, scope comparisons and supervised timing work establish complementary evidence about what information supports investigation. Together, the work supports candidate hypotheses rather than reliable general-purpose attribution.

Proposed Spring 2027 problem: Can frozen, interpretable outage signatures prioritize independently confirmed causes across new countries and incident groups? Prioritize blinded historical review inside and outside promising clusters, multiple causes within countries, independent incident identifiers and a held-out external cohort. Consider additional measurement signals and regional/ASN scope only after strengthening validation. No new historical labeling is part of this presentation revision.

End with the practical implication: a future investigator could use the candidate groups to decide where to look next, while documentary evidence remains necessary to establish an outage cause. Invite questions using the backups.
""",[F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md','docs/handoff.md'],45,'Both')

# Backup slides retain complementary contributions with their own populations and targets.
slide('B1','Exact cross-algorithm memberships',"""
- Jaccard compares actual event membership, not just median feature profiles.
- All three exam branches share 37 observations, including 20 confirmed exams.
- All 37 shared exam observations come from Syria.
- The three-way cable intersection has 129 observations but only three confirmed causes.
""",image('signal_membership_overlap.png','Six signal-only pairwise Jaccard similarities for exam and cable-cut branches',
'Experimental data. Corresponding branches are selected using confirmed labels after fitting. These overlaps do not provide independent historical confirmation.'),"""
The exact values are Ward/complete .931 and .662, Ward/GMM .638 and .635, and complete/GMM .685 and .774 for exams and cable cuts respectively. The cable three-way intersection includes two confirmed cable cuts, one other confirmed cause and 126 unknowns. Broad agreement can preserve a large heterogeneous group rather than increase target purity.

These signal comparisons have qualifying branches for all three algorithms. In broader combined-feature analyses, GMM has no qualifying cable branch under the evidence rule. A numerical zero from an absent branch must be described as unavailable branch evidence rather than a discovered disjoint cable cluster. Shared memberships and similar profiles are distinct from independently verified causes.
""",[F+'membership_overlap.csv',F+'shared_membership_causes.csv',F+'shared_membership_geography.csv',F+'branch_definitions.csv'],60,'Michael')

slide('B2','Cuts, internal metrics and model selection',"""
- Eight is a fixed comparison, supported by broader diagnostic sweeps.
- Hierarchical label-independent selection uses separation, cluster size and stability.
- GMM uses information criteria with convergence, occupancy, size and stability checks.
- Maximum-AMI cuts are exploratory because they use the evaluated labels.
""",existing(C+'figures/metric_curves.png','Saved comparative clustering metric curves across cluster or component counts',
'Experimental data. Different feature configurations define different distance geometries.')+'\n\n'+existing(C+'figures/eight_metric_heatmap.png','Internal and descriptive external scores for all nine fixed-eight configurations',
'Experimental data. Cause AMI uses 71 confirmed labels; shutdown AMI uses 123 known binary labels. Neither is held-out accuracy.'),"""
The original comparison evaluates cuts/component counts two through twenty-four. Silhouette is larger for more separated partitions. BetaCV divides mean within-cluster pair distance by mean between-cluster pair distance. Stability is mean adjusted Rand agreement on five refitted 80% subsamples. AMI and ARI compare a fitted partition with the available labels after fitting.

Label-independent hierarchy selection prefers minimum cluster size 2% and stability at least .5, then maximizes silhouette. Fallbacks are explicitly recorded. GMM selection minimizes BIC among converged, occupied components with hard minimum size five and a stability preference. It relaxes stability when required. BIC comparisons belong within the same input space. Some label-independent choices produce very few broad clusters or a diagnostic fallback, which motivates the common eight view without claiming that eight is optimal.

For example, full-cohort signal-only selected cuts are two for both hierarchies; the selected GMM has nine components. These choices answer a label-independent geometry question. The report separately marks maximum-cause-AMI rows as exploratory. The final held-out study fixes eight and only repeats covariance selection on training countries.
""",[C+'all_scores.csv',C+'model_summary.csv',C+'COMPARATIVE_CLUSTERING_SUMMARY.md',F+'evaluation.csv'],90,'Michael')

slide('B3','GMM covariance and membership confidence',"""
- GMM complements the hierarchical models with Gaussian components.
- Fixed-eight full-cohort covariance: diagonal for signals, full for timing and combined.
- High component confidence does not establish cause confidence.
- Confidence filtering does not consistently improve held-out cause accuracy.
""",existing(C+'figures/gmm_information_criteria.png','Saved GMM information criteria comparison across component counts and covariance forms',
'Experimental data. Compare information criteria within each feature configuration.')+'\n\n'+existing(C+'figures/gmm_uncertainty.png','Saved GMM component membership uncertainty by feature configuration',
'Experimental data. Membership probabilities refer to components, not outage causes.'),"""
All principal GMM fits use eight components. In held-out evaluation, diagonal, tied and full covariance candidates are fit on training countries only and ranked by convergence, hard component-size preference and BIC. The final protocol uses seed 17, three initializations, maximum 400 iterations, tolerance .001 and regularization 1e-5.

At a .95 component-confidence threshold, signal-model accuracy falls from 35.2% on 71 confirmed observations to 21.2% on 52 retained observations. Timing changes from 74.6% on 71 to 76.9% on 65. Combined changes from 40.8% on 71 to 42.0% on 69. These are selected-subset accuracies, not matched-denominator performance gains or calibrated cause probabilities. The saved legacy GMM reproducibility issue remains separate from this newly executed final analysis.
""",[C+'gmm_scores.csv',C+'model_summary.csv',C+'gmm_uncertainty.csv',F+'gmm_confidence_sensitivity.csv',F+'heldout_predictions.csv'],60,'Michael')

per=rd(F+'per_cause_metrics.csv')
timing_per=per[per.configuration.eq('temporal')][['algorithm','cause','precision','recall','f1','support','countries']]
slide('B4','Cause-specific performance and abstentions',"""
- Six-class metrics retain rare causes and abstentions.
- Favorable overall accuracy is dominated by the better-supported exams category.
- Precision, recall, F1 and support must be interpreted together.
""",existing(F+'figures/per_cause_performance.png','Final per-cause precision and recall for all nine configurations',
'Experimental data. Supports: 39 exams, 14 cable cuts, nine technical, four government ordered, three maintenance, two power outage observations.')+'\n\n'+existing(F+'figures/confusion_matrices.png','Final six-cause confusion matrices with an explicit abstention column',
'Experimental data. Each configuration evaluates 71 confirmed observations. No unknown cause is used as a negative class.'),"""
The table below provides exact timing-only class metrics for the three algorithms. Full nine-configuration values are in per_cause_metrics.csv. Precision measures correct assignments among assignments to that category; recall measures the fraction of actual examples recovered. Macro precision/recall/F1 average over the six real categories. Balanced accuracy equals their mean recall. Abstain is a prediction column, not a seventh true cause.

"""+mdtable(timing_per)+"""

Power and maintenance estimates are based on two and three examples, so apparent successes or failures have little precision. The scope of a useful descriptive signature can differ from the scope of useful held-out inference. Avoid inferring a single best algorithm from one overall score.
""",[F+'per_cause_metrics.csv',F+'evaluation.csv']+[F+f'confusion_{a}_{c}.csv' for a in ['ward','complete','gmm'] for c in ['signal','temporal','combined']],90,'Grant')

ab=rd(F+'temporal_ablation.csv')
slide('B5','Detailed temporal ablation',"""
- Identical rows and eight clusters isolate each added temporal group.
- The two cyclic start-hour dimensions form one conceptual feature group.
- Duration partly overlaps information in sustained signal-drop length.
- Feature changes affect cluster geometry and branch preservation.
""",existing(F+'figures/temporal_ablation.png','Saved hierarchical temporal ablation comparing held-out accuracy and descriptive cause AMI',
'Experimental data. Accuracy and AMI answer different questions. The table below retains both and the internal diagnostics.'),"""
"""+mdtable(ab[['algorithm','configuration','silhouette','beta_cv','stability','cause_ami','shutdown_ami','accuracy','balanced_accuracy','macro_f1']])+"""

Documented duration correlates with AP sustained-drop length at Spearman .720, and with BGP length at .303. This suggests redundancy, not proof of why a model changes. The earlier half-weight temporal-block experiment remains a sensitivity analysis, not a label-optimized weight search. All feature additions are retrospective. No GMM ablation or new model family was added in the final study.
""",[F+'temporal_ablation.csv',F+'ablation_branch_preservation.csv',F+'duration_spearman_correlations.csv',C+'temporal_weight_sensitivity.csv'],60,'Michael')

cuts=rd(F+'neighboring_cuts.csv')
slide('B6','Complete-linkage neighboring cuts',"""
- Five, eight and fourteen are prespecified views of the same saved hierarchy.
- Exam membership stays identical between cuts eight and fourteen.
- Finer cable cuts trade target capture against branch size.
""",existing(F+'figures/signature_dendrograms.png','Saved complete-linkage signal dendrograms at cuts five, eight and fourteen',
'Experimental data. Cause names indicate candidate associations. Labels do not independently validate the branches selected using those labels.'),"""
"""+mdtable(cuts)+"""

At five clusters, larger branches capture more labeled exams and cable cuts but include more other observations. The eight-cluster exam branch contains 54 observations and is unchanged at fourteen. The cable branch decreases from 308 to 225 to 181, with target counts thirteen, eleven and eight. Its confirmed target fraction is 13/17, 11/14 and 8/10 respectively. Do not call a label-favorable cut independently optimal.
""",[F+'neighboring_cuts.csv',F+'branch_characterization.csv',C+'models/complete_signal_tree.joblib'],60,'Michael')

slide('B7','Additional traces and label coverage',"""
- Confirmed examples, all branch members and outside observations have different denominators.
- Unknown branch members are not confirmed examples of the associated cause.
- Cached traces require a positive baseline and sufficient coverage.
""",image('four_country_cable_examples.png','Distinct cable-cut observations from Bolivia, Djibouti, Egypt and Madagascar',
'Experimental data. Distinct documented dates prioritize geographic diversity without establishing incident independence.')+'\n\n'+existing(F+'figures/aggregate_signal_traces.png','Full median and interquartile profiles for confirmed causes, all branch members and observations outside the branches, with time-varying counts',
'Experimental data. Lower panels show actual available counts. The large outside/branch profiles must not be read as verified cause profiles.'),"""
BGP and probing each pass the stricter cached baseline check for 508 of 512 observations. The normalized plots use 24-hour and seven-day pre-event medians respectively, at least 80% numeric baseline coverage, and complete native ten-minute bins. There is no interpolation across missing bins. The confirmed cable aggregates contain thirteen usable observations and the exam aggregates contain thirty-nine.

All plotted event panels share the same normalized signal scale. Outage-end boundaries are specific to each observation; onset-aligned aggregate medians combine different durations. Gradual aggregate recovery can result from that alignment rather than gradual recovery in every incident. The saved trace-representatives table provides event IDs for inspection.
""",[F+'trace_baseline_coverage.csv',F+'trace_representatives.csv',F+'aggregate_traces.csv',F+'aligned_signal_measurements.csv'],60,'Michael')

slide('B8','Complementary supervised shutdown comparison',"""
- Earlier binary target: shutdown versus other documented outage.
- Country cohort: **126 known labels**, comprising **95 positives/31 negatives**.
- Random-forest timing AUC exceeds the tested signal and combined alternatives.
- The eleven-feature shape set differs from the final seven-signal set.
""",image('earlier_supervised_binary_auc.png','Earlier random-forest binary shutdown AUC for timing, signal shape and combined features with country-bootstrap intervals',
'Earlier experimental data. Leave-one-country-out predictions; error bars resample countries. The denominator and binary target differ from the final six-cause evaluation.'),"""
For the same random forest, country-held-out AUC is .901 timing only, .620 signal shape only and .824 combined. The country-bootstrap intervals are [.754,.977], [.177,.810] and [.259,.971]. AUC measures binary ranking across positive/negative examples, not the fraction of six-cause assignments correct. These are results saved in supervised_report.md, not new model fits for this revision.

The original draft's cross-scope table combined the best values from logistic regression and random forest in different cells. We use a single explicitly named estimator here. The earlier all-scope population has 222 labels (176/46), while this country population has 126 (95/31) across 29 recorded countries. That historical country count uses its original imports and is not the final cohort's 30-country count. The final common cohort recomputes timing while preserving Namibia's NA code.

Random five-fold combined-feature RF AUC is .956 in the earlier country cohort versus .824 under country holdouts. This demonstrates sensitivity to the split protocol; it does not isolate a causal amount of country memorization. A separate older notebook's cluster-indicator improvement is omitted from principal claims because its protocol differs and its paired interval includes zero.
""",['results/supervised_report.md','scripts/06_supervised_baseline.py','scripts/05_cluster.py','docs/handoff.md'],75,'Grant')

slide('B9','Complementary cross-era timing evaluation',"""
- Earlier data support a timing-only comparison without historical measurement features.
- Logistic regression trains on 2018–2021 and tests on the later country cohort.
- Binary transfer AUC is **.885** on **126 later labels**.
- Temporal transfer does not establish performance in new countries or at alert onset.
""",image('earlier_temporal_transfer.png','Earlier timing-only logistic regression AUC within 2018 through 2021 and transfer to the 2022 onward country cohort',
'Earlier experimental data. Within-era LOCO uses 194 historical country labels (149/45); transfer trains on those historical labels and tests on 126 later country labels (95/31).'),"""
Destination Unreachable provides historical timing and documented causes for the earlier analysis. The saved timing report starts with 1,704 records, 1,581 with country code and usable positive-duration times, then applies the earlier population rules. Its historical country training cohort contains 194 labels (149 shutdown/45 outage) across 41 recorded countries. The country-held-out within-era logistic AUC is .890, while training on the historical cohort and testing later country labels gives .885. The analogous all-scope transfer is .727, so transfer is not universally equally strong.

These features are local-hour sine/cosine, documented recurrence and duration. The same countries can occur in both eras; this transfer experiment is not a country-held-out external test. The later test labels use strict KeepItOn/documentation rules, while the earlier labels derive from named historical causes. Label and documentation shifts limit comparability. The older claim of a universally stable mechanism is therefore replaced by a narrower result on these saved cohorts.

Timing distributions in the earlier all-scope report show early-morning and daily-recurring patterns, but those percentages use 219 historical and 222 later all-scope labels rather than the 194/126 country cohorts plotted here. They are not overlaid on this figure.
""",['results/timing_baseline_report.md','scripts/08_du_timing_baseline.py','data/processed/du_2018_2021.csv'],60,'Grant')

slide('B10','KeepItOn matching audit',"""
- Among 4,915 engineered observations: **515 loose matches**, **165 strong matches**.
- Removed match categories: **338 subnational**, **12 nationwide records longer than 30 days**.
- Documentation overrides contradictory matched shutdown records.
- Strong matches are not the same count as final positive labels.
""",image('keepiton_match_audit.png','Loose versus strong KeepItOn matching counts among 4915 engineered observations',
'Experimental data from saved matching fields. The 350 removed match rows are a match-quality audit, not exclusions from the final 512-observation cohort.'),"""
The matching helper first filters to full-network KeepItOn records. An observation's UTC start day must lie from one day before KIO start through one day after a known KIO end, or two days after start when the end is absent. It prefers a nationwide match, then the nearest start, when windows overlap. This is more precise than the old draft's shorthand of an always-fixed −1/+2-day window.

The strong flag requires a nationwide match and a record not exceeding thirty days. Among the saved 515 matched rows, 338 are subnational and twelve additional nationwide rows exceed that duration. The remaining 165 are strong matches. Because documented shutdown causes can independently supply positives and documented contradictions can block matched positives, strong-match counts do not equal positive-label counts.

Before earlier clustering population filters, the 4,915-row labeled file has 202 binary positives and 66 negatives. The earlier all-scope analysis then has 176/46 among 4,098 rows, and the final common cohort has 92/31 among 512 rows. Named causes and binary labels have separate confirmation/coverage requirements. No source labels were changed in this revision.
""",['data/processed/observations_labeled.csv','data/processed/kio_2022_2025.csv','scripts/03_build_episodes.py','scripts/04_label_observations.py',C+'cohort.csv'],60,'Grant')

slide('B11','Geographic sensitivity and dependence',"""
- Labeled observations remain geographically concentrated.
- Rescoring stored predictions differs from refitting after country removal.
- Country weighting exposes a different balance of successes and failures.
- Country-day proxies cannot guarantee independent incidents.
""",existing(F+'figures/confirmed_label_coverage.png','Final confirmed causes by country and unknown-label coverage',
'Experimental data. Thirty labeled countries occur among eighty countries in the final cohort. Namibia NA is preserved as a valid code.'),"""
Timing-only observation-weighted versus country-weighted accuracies are .704/.477 Ward, .732/.467 complete and .746/.529 GMM. Giving each country equal weight reduces the impact of repeated exams in Syria and Iraq. This is still an evaluation on selectively documented labels rather than a causal adjustment for geography.

In prior full-cohort refit sensitivities, removing Iran/Iraq/Syria reduces signal cause AMI from .384 to .136 Ward, .444 to .156 complete, and .325 to .045 GMM. These are descriptive refitted partitions. By contrast, heldout_country_exclusion_sensitivity.csv rescores stored genuine holdout predictions after excluding some countries. It is not an additional refit. The final cohort retains 25 later overlapping records and eight observations involved in repeated model vectors for explicit sensitivity analysis; neither count proves a set of independent duplicate incidents.

No labeled country has more than one confirmed cause class. Within-country label permutations cannot resolve that confounding because there is no within-country cause variation to permute. A future validation cohort needs multiple causes within countries and independent incident IDs.
""",[F+'evaluation.csv',F+'country_specific_performance.csv',F+'heldout_country_exclusion_sensitivity.csv',C+'geographic_and_overlap_sensitivity.csv',C+'manifest.json',F+'confirmed_cause_country_counts.csv'],60,'Grant')

replay=rd(F+'prior_prediction_reconciliation_summary.csv')
slide('B12','AI use, implementation audit and corrected evaluation',"""
- Codex and Claude Code supported implementation, analysis, figures and documentation.
- Final cause mappings abstain on tied training majorities.
- An earlier GMM held-out replay discrepancy remains unresolved.
- Seven executed notebooks and 141 saved-artifact checks support the final results.
""",'No data figure. Use the reconciliation table in the notes when discussing the audit.',"""
Grant's original deck and brief attribute script, testing and presentation support to Claude Code. Michael's Codex workflow covers measurement collection, feature diagnostics, clustering notebooks, final evaluation and this Markdown/figure preparation. AI assistance does not validate historical causes. Human team review of claims and source evidence remains necessary.

Earlier cluster-to-cause mappings broke tied counts by row order. One combined-Ward training cluster contained one exam, one cable cut and one generic technical example; its arbitrary assignment affected 21 Syrian test observations. The final implementation abstains when no unique training-majority cause exists. These results replace earlier held-out tables throughout the principal presentation.

"""+mdtable(replay)+"""

The separate Iraq signal-GMM diagnostic reruns the current legacy code under its original majority rule, yet changes fourteen of seventeen saved predictions. The final implementation gives repeatable new predictions, but the precise earlier run-state/environment difference is unavailable. It is unresolved and not explained solely by tied majorities. New GMM and final held-out tables use the freshly executed outputs. Saved full-cohort GMM models reproduce their stored memberships.

The final research series has seven successfully executed notebooks, zero cell errors, and 141 saved-artifact checks, with source/input hashes recorded. Those checks establish internal consistency and preservation of inputs, not causal validity. Minor trace-array and plotting-variable failures were corrected and rerun in the research workflow. This presentation revision conducts no new fitting or historical labeling and preserves the PPTX/build script.

The modeling notebooks reproduce analyses from hashed feature inputs. The older handoff separately notes that the original feature-builder script referenced by the documentation is missing from the repository. It remains absent at presentation review, so complete end-to-end reconstruction of every source feature has not been demonstrated. Recover and version that builder before making that broader reproducibility claim.
""",[F+'implementation_audit.csv',F+'prior_prediction_reconciliation_summary.csv',F+'legacy_gmm_IQ_fold_replay.csv',F+'legacy_gmm_IQ_fold_diagnostics.csv',F+'notebook_execution.csv',F+'verification_checks.csv',F+'manifest.json','docs/presentation_brief.md'],90,'Both')

slide('B13','Future independent validation protocol',"""
- Freeze feature definitions, model configurations, branch rules and thresholds.
- Investigate unknown observations both inside and outside candidate groups.
- Blind historical review where possible and seek several causes within each country.
- Identify incidents independently and reserve an external country/incident test cohort.
""",'No image. A concise protocol checklist is sufficient.',"""
Sample candidate and comparison observations across countries, including observations on which algorithms disagree. Reviewers should avoid seeing a model-suggested cause before examining historical sources when feasible. Record unsuccessful investigations as unknown rather than forcing a label. Separate multiple observations of one incident before evaluating the frozen rules on an external cohort.

Do not add current model suggestions back into ground truth. Estimate coverage and confirmation rates as well as precision among confirmed records, so selective documentation remains visible. More non-shutdown labels help the complementary binary task, while multiple named causes within countries address the broader cause question. Additional signals and finer scopes are later extensions after this validation foundation improves. This protocol is proposed and has not been executed.
""",[F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md',F+'unlabeled_candidates_for_future_review.csv','docs/handoff.md'],60,'Both')

assert len([s for s in slides if s['number'].isdigit()])==15
assert sum(s['seconds'] for s in slides if s['number'].isdigit())==900
delivery={
'1':"Our project asks whether recurring network outage behavior can help us understand its causes. We will show the signatures we found, how they vary across countries, and what happens when we test cause suggestions on countries excluded from training.",
'2':"IODA measurements tell us that connectivity changed, but understanding why requires investigation. We use unsupervised clustering to look for recurring patterns despite sparse labels. We then separate two questions: whether a cluster resembles documented causes, and whether that association supports cause suggestions on new observations.",
'3':"The funnel separates our full data preparation work from the common modeling cohort. We began with 7,183 documented observations and produced 4,915 engineered records. Of 632 country-level observations, 512 have the required signals and timing. Every principal configuration uses those same 512 rows. Only 71 have a confirmed named cause, so labels are a limited evaluation resource.",
'4':"These are different validation targets. Specific-cause confirmation gives us 71 known examples and 441 unknowns. The binary shutdown target has 92 positives, 31 negatives and 389 unknowns. KeepItOn can support that binary target without confirming a specific cause. We use stricter matching and retain unknowns instead of treating them as negatives.",
'5':"The seven signal dimensions describe typical and deepest sustained losses, how long each signal remains depressed, and how much the losses overlap. The diagram is conceptual. Actual features use each entity's pre-event baseline. Timing adds cyclic local start hour, daily recurrence and total duration. Those last two can involve later information, which makes the timing experiments retrospective.",
'6':"We compare Ward, complete linkage and GMM on signals, timing and their combination. Eight clusters or components keeps the comparison consistent; it is not an established number of causes. Labels do not enter clustering. We examine separation, stability, label association and then held-out cause assignment. Codex and Claude Code assisted implementation, but saved outputs and audit checks support the claims rather than AI-generated explanations.",
'7':"This is an earlier, separate experiment with eleven signal-shape features and a binary shutdown target. Country-only groups show stronger label agreement than mixed scopes across these cuts. The units and labels differ across scope, so this motivates our country focus without claiming that regional or ASN outages contain no useful structure.",
'8':"The eight-cluster complete-linkage tree contains two interpretable candidate branches. The exam branch has 54 observations, but only 22 confirmed labels. The cable branch has 225 observations with only 14 confirmed labels, eleven of them cable cuts. We use existing labels to interpret these branches after fitting. The unknown members remain unknown, regardless of how recognizable the branch looks.",
'9':"These are confirmed-cause profiles rather than profiles of entire unlabeled branches. Exams often show large simultaneous losses, whereas cable examples tend to lose more probing reachability than routing visibility. The shading shows variation. The cable trace count is thirteen of fourteen because of stricter visualization baseline checks. The next slide shows why a median alone misses important geographic differences.",
'10':"Here is a short data walkthrough. In Iraq, routing remains partly visible while probing falls much further. Syria's example has a deeper routing loss, and Tajikistan shows another partial pattern. Cable examples below show probing losses with smaller BGP changes. The algorithmic groups overlap substantially, but the shared exam core is entirely Syrian. Similar memberships therefore support consistency, while country confounding remains.",
'11':"We now exclude the entire test country from scaling, clustering and cause mapping. These corrected results evaluate the same 71 confirmed causes. Timing-only accuracy is about seventy to seventy-five percent, above the fifty-five-percent majority baseline. Signals and the tested combinations perform worse. However, balanced accuracy is only about thirty-five to forty-one percent for timing, showing that strong overall performance does not extend equally across causes. These are retrospective assignments, and the final mapping abstains when the training labels tie.",
'12':"Adding timing information changes the clustering geometry. For complete linkage, duration and start hour each help relative to signals alone, but adding every dimension together is much worse than timing alone. That does not establish that network measurements are inherently harmful. Grant's earlier binary supervised experiments also favor timing, but their AUC scores use a different target and cohort, so we keep the evidence separate.",
'13':"Selective inference asks whether we can suggest a cause for a subset and abstain elsewhere. A vote requires a training-supported cause branch. At two-vote signal agreement, we flag 73 observations for cable-cut investigation. Six of seven confirmed flags are cable cuts, but the other 66 flags are unknown. We recover six of fourteen known cable cuts and miss eight. Requiring all three algorithms leaves no confirmed flags to evaluate, so precision becomes undefined. This is a way to prioritize review, not a validated detector.",
'14':"Most of the cohort has no confirmed cause. The labels cover thirty of eighty countries, and no labeled country contains multiple confirmed cause types. Exams are especially concentrated in Syria and Iraq. Recurring records may also share incidents, while timing uses retrospective information. We therefore cannot separate every geographic explanation from a cause explanation or claim accuracy on the unknown majority.",
'15':"We found recurring candidate outage signatures and measured their consistency across algorithms. Timing performs best for the retrospective cause-assignment tests, while selective signal agreement can suggest observations worth investigating. The next step is independent historical validation with frozen rules, diverse countries and incident-level separation. The method can guide an investigator's next question while documentary evidence establishes the cause."
}
for s in slides:
    if s['number'].isdigit():s['delivery']=delivery[s['number']]
head=R/'docs/slides_final_draft.md'
overview="""# Recurring Signatures in Internet Outages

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
"""
overview+='\n'.join(f"| {s['number']} | {s['title']} | {s['presenter']} | {s['seconds']} |" for s in slides if s['number'].isdigit())
overview+='\n\n**Total main-slide budget: 900 seconds (15:00).** Backups B1–B13 are outside this budget. The main talk integrates the data walkthrough and AI-use disclosure required in the original course brief.\n'
parts=[overview]
for s in slides:
    if s['number']=='B1':parts.append('\n# Backup slides\n\nOptional reference material for questions, excluded from the main talk.\n')
    dur=f"{s['seconds']//60}:{s['seconds']%60:02d}"
    sources='\n'.join('- `'+p+'`' for p in s['sources'])
    notes=('**Delivery focus:** '+s['delivery']+'\n\n**Reference detail:**\n\n' if 'delivery' in s else '')+s['notes']
    parts.append(f"\n---\n\n## Slide {s['number']}: {s['title']}\n\n**Slide content**\n\n{s['content']}\n\n**Visual**\n\n{s['visual']}\n\n**Speaker notes**\n\n{notes}\n\n**Sources**\n\n{sources}\n\n**Suggested presentation time**\n\n{dur}. Presenter: {s['presenter']}."+(' Optional backup.' if not s['number'].isdigit() else '')+'\n')
parts.append("""
---

## Team review decisions

- Confirm the presenter handoffs and rehearse the 15-minute main sequence, especially slides 10, 11 and 13.
- Decide whether a live demonstration is useful. The current plan uses cached traces on slide 10 and does not rely on Internet access or unverified probabilities.
- Approve the broader specific-cause framing while retaining the complementary shutdown work in notes and backups.
- Keep the legacy GMM replay limitation visible. Use only corrected final held-out results until the historical discrepancy is resolved. Recover and version the missing feature-builder script before claiming end-to-end feature reconstruction.
- Rebuild the PowerPoint and update its generation script only after the team reviews this Markdown.
""")
head.write_text('\n'.join(parts),encoding='utf8')
(R/P/'slide_manifest.json').write_text(json.dumps(slides,indent=2),encoding='utf8')
print('Wrote',head,'with',len(slides),'slides and a 900-second main budget')
