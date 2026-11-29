"""Write the requested self-contained final research synthesis."""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np
import nbformat
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final_study as s
d=s.data()
ev=s.read("evaluation.csv")
per=s.read("per_cause_metrics.csv")
ab=s.read("temporal_ablation.csv")
overlap=s.read("membership_overlap.csv")
select=s.read("selective_metrics.csv")
branches=s.read("branch_definitions.csv")
held=s.read("heldout_predictions.csv")
base=s.read("majority_baseline.csv")
diff=s.read("feature_performance_differences.csv")
known=d[d.confirmed_cause.ne("")]
# Country-weighted selective precision, supplemental to observation-weighted estimates.
patterns=s.read("membership_patterns.csv")
weighted=[]
for (config,cause),g in patterns.groupby(["configuration","cause"]):
    for threshold in (1,2,3):
        other=patterns[patterns.configuration.eq(config)&patterns.cause.ne(cause)].set_index("event_id").votes
        conflict=g.event_id.map(other).ge(threshold)&g.votes.ge(threshold)
        labeled=g[g.truth.ne("")&g.votes.ge(threshold)&~conflict]
        precision=labeled.assign(correct=labeled.truth.eq(cause)).groupby("country").correct.mean()
        weighted.append(dict(configuration=config,cause=cause,threshold=threshold,
                             countries=len(precision),country_weighted_precision=precision.mean()))
s.save("country_weighted_descriptive_precision.csv",pd.DataFrame(weighted))
# Reconcile prior predictions explicitly rather than assuming unchanged tie decisions.
old=s.prior.read("heldout_cause_assignments.csv")
old["predicted"]=old.predicted.fillna("abstain").replace("","abstain")
check=old.merge(held,on=["event_id","algorithm","configuration"],suffixes=("_old","_new"))
check=check[check.truth_new.ne("")]
s.save("prior_prediction_reconciliation.csv",check[check.predicted_old.ne(check.predicted_new)])
reconcile=[]
for (a,c),g in check.groupby(["algorithm","configuration"]):
    reconcile.append(dict(algorithm=a,configuration=c,observations=len(g),
        prior_accuracy=g.truth_new.eq(g.predicted_old).mean(),final_accuracy=g.truth_new.eq(g.predicted_new).mean(),
        changed_predictions=g.predicted_old.ne(g.predicted_new).sum()))
s.save("prior_prediction_reconciliation_summary.csv",pd.DataFrame(reconcile))
executions=[]
for p in sorted((s.ROOT/"notebooks/final_clustering_evaluation").glob("*.ipynb")):
    book=nbformat.read(p,as_version=4);nbformat.validate(book)
    codes=[c for c in book.cells if c.cell_type=="code"]
    errors=sum(o.output_type=="error" for c in codes for o in c.outputs)
    assert errors==0 and all(c.execution_count is not None for c in codes)
    executions.append(dict(notebook=p.name,code_cells=len(codes),errors=errors,executed=True))
s.save("notebook_execution.csv",pd.DataFrame(executions))
manifest_path=s.OUT/"manifest.json"
manifest=json.loads(manifest_path.read_text())
manifest["final_code_hashes"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (s.ROOT/"notebooks/final_clustering_evaluation").glob("*.py")}
manifest["notebook_hashes"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (s.ROOT/"notebooks/final_clustering_evaluation").glob("*.ipynb")}
manifest_path.write_text(json.dumps(manifest,indent=2),encoding="utf8")
# Include a grouped target comparison without relabeling original six classes.
grouped=[]
for (a,c),g in held[held.truth.ne("")].groupby(["algorithm","configuration"]):
    target=lambda x:x if x in ("exams","cable-cut","abstain") else "other"
    truth=g.truth.map(target);pred=g.predicted.map(target)
    from sklearn.metrics import precision_recall_fscore_support
    p,r,f,n=precision_recall_fscore_support(truth,pred,labels=["exams","cable-cut","other"],zero_division=0)
    for i,label in enumerate(["exams","cable-cut","other"]):
        grouped.append(dict(algorithm=a,configuration=c,cause_group=label,precision=p[i],recall=r[i],f1=f[i],support=n[i]))
s.save("grouped_three_category_metrics.csv",pd.DataFrame(grouped))

sections=[]
def add(title,text):sections.append("## "+title+"\n\n"+text.strip())
t=s.prior.table
cols=["algorithm","configuration","silhouette","beta_cv","stability","cause_ami","shutdown_ami",
      "accuracy","selective_accuracy","balanced_accuracy","macro_precision","macro_recall","macro_f1","coverage","abstention_rate",
      "country_weighted_accuracy","delta_accuracy","delta_ci_low","delta_ci_high"]
add("A. Executive summary",f"""
This final study preserves **512 country-level outage observations across {d.country_code.nunique()} countries**, including **71 confirmed named causes across {known.country_code.nunique()} countries**, and evaluates nine fixed-eight algorithm/feature configurations. Ward, complete linkage and GMM receive signal-only, temporal-only and combined inputs. Cause labels are reserved for provisional mapping and validation after unsupervised fitting. Documented starts span {d.start_utc.min()} through {d.start_utc.max()}. The remaining 441 observations have no confirmed named cause.

Timing-only country-held-out accuracy is **70.4% Ward, 73.2% complete and 74.6% GMM**, compared with **11.3%, 18.3% and 35.2%** using signals alone. All combined models fall below timing alone. The majority baseline is **54.9%**. Timing's balanced accuracies are only **35.4%, 41.4% and 37.5%**, showing substantial minority-cause failures despite favorable overall accuracy.

Signal-only Ward/complete exam branches have Jaccard **0.931** (54 shared observations), but exam cause transfer is weak. For signal-only selective cable-cut suggestions, two-algorithm agreement yields **6 correct of 7 confirmed flags (85.7% precision)** and captures **6/14 confirmed cable cuts (42.9% recall)**. Its 73 flags include 66 unknowns, so that precision does not validate most flagged observations. Three-algorithm agreement leaves no confirmed cable-cut flags in held-out evaluation.

The evaluation distinguishes descriptive cause associations, retrospective signature characterization and country-held-out cause assignment. Exams and cable cuts recur as candidate signal patterns, but independent cause inference remains uncertain. All six named causes are retained and unknown labels remain unknown. The tables below include minority-class performance, coverage and country-based uncertainty.

Independent historical investigation is deferred. No confirmed source labels are created or changed.
""")
manifest=json.loads((s.OUT/"manifest.json").read_text())
audit=s.read("implementation_audit.csv")
add("B. Implementation audit and reproducibility",f"""
Repository base commit: {manifest['final_base_commit']}. Original comparative study remains under notebooks/comparative_clustering/ and results/comparative_clustering/. New work is isolated in final_clustering_evaluation/ subdirectories.

{t(audit)}

Input hashes:

{t(pd.DataFrame(manifest['input_hashes'].items(),columns=['path','SHA256']))}

Dependencies: {manifest['dependencies']}. Python {manifest['python']}. Random seeds are 17/41 for inherited GMM initialization, 17 for subsamples, 99 for country accuracy bootstraps and 83 for selective precision intervals.

All seven notebooks executed successfully with zero cell errors; notebook_execution.csv records their status. GMM training-fold fits use seed 17, three initializations, maximum 400 iterations, tolerance .001 and covariance regularization 1e-5. The manifest records both input and reference-output hashes, supporting-code hashes and final protocol settings.

The cohort has finite values in all eleven dimensions. Continuous variables are standardized within a fit, recurrence stays 0/1, signed drops remain, and duration log1p is applied once. Local hour uses the existing first-country-zone integer-hour convention, with 12 ambiguous-zone records flagged. Duration and recurrence can use information after onset, so these are retrospective models.

The source feature table contains 4,915 observations, including 632 country-level rows. Requiring the seven signal dimensions and valid timing leaves this fixed 512-row cohort: 119 country rows lack complete signals and one additional row lacks timing. No missing-value imputation is introduced. The cohort retains 25 overlap candidates and eight repeated model vectors for consistency; these are investigated as dependence concerns rather than silently removed.

Signal inputs are typical relative BGP/AP drop, deepest sustained BGP/AP drop, longest sustained BGP/AP drop duration, and BGP–AP drop overlap. The two signal durations enter as log1p(minutes); drops remain signed percentages and overlap remains the existing ratio. Timing uses sin(2πh/24), cos(2πh/24), a same-entity start within 24±1 hours of another documented observation, and log1p(documented duration in hours). The recurrence calculation can use later observations. Country IDs and all labels are excluded from clustering inputs. IBR is not a dimension of this comparison.

Strict binary shutdown labels are a separate inherited evaluation target: **92 positive, 31 negative and 389 unknown**. Shutdown AMI uses only the 123 known binary labels; named-cause AMI uses only the 71 confirmed causes. Unknowns are not negatives. These targets have different coverage and should not be conflated.

Audit corrections are confined to new artifacts. Final cause mappings abstain when the largest training cause counts tie. Earlier row-order or alphabetical tie breaking could materially change accuracy: one combined-Ward training cluster had one example each of exams, cable cut and generic technical, affecting 21 Syrian test observations. Such a cluster cannot support a unique cause. Preliminary alphabetical mappings remain in fold_cache/ for audit; final tables use fold_cache_unique_majority/.

GMM covariance selection is rerun using training countries only; convergence, minimum hard size five and BIC determine the choice at fixed k=8. This can differ from the full-cohort covariance. The earlier six held-out configurations are reconciled in prior_prediction_reconciliation.csv.

{t(pd.DataFrame(reconcile))}

Not every GMM discrepancy is explained by the tie correction. Replaying the **current prior implementation** for the Iraq signal-only fold under its original row-order majority rule changes **14 of its 17 saved predictions**. The new fit repeats consistently. Legacy saved outputs therefore do not fully reproduce under the currently available implementation/environment. The exact earlier run state is unavailable, so its root cause is unresolved; do not attribute all changes to tied majorities. legacy_gmm_IQ_fold_replay.csv and diagnostics preserve this evidence. The final report uses newly executed final fold outputs throughout.

Recovery notes: an initial aggregate-trace failure from testing a NumPy array as a Boolean was fixed by testing its length. Plotting failures from shadowed branch/country table variables were fixed by giving the tables distinct names. All affected notebooks were rerun. Windows emitted nonfatal Jupyter selector-thread and unavailable-WMIC CPU-discovery messages; notebook execution completed. Earlier notebooks/results were preserved.
""")
add("C. Complete comparative evaluation",f"""
All nine primary models use eight clusters/components, fixed before held-out performance. In each country fold every observation from that country is excluded from scaler fitting, clustering and cause mapping. Ward assigns by minimum incremental SSE; complete linkage by minimum maximum member distance; GMM by posterior assignment. Provisional causes are training-confirmed cluster majorities, with abstention for unsupported clusters. No additional supervised model is trained.

Inherited full-cohort fixed-eight GMM covariance choices are **diagonal for signals**, **full for timing**, and **full for combined**. They were chosen by BIC with converged/eight-component/minimum-size checks and a stability preference, without cause labels. Each held-out fold reselects among diagonal, tied and full covariance using training-only convergence, size and BIC. Per-observation covariance choices are stored with predictions. A separate nested search over cluster counts and GMM temporal ablations was not added; the fixed-eight comparisons and targeted hierarchical ablations have priority.

{t(ev[cols])}

The training-majority reference:

{t(base)}

Paired accuracy differences are evaluated against that training-only baseline. Feature comparisons use paired predictions on identical observations:

{t(diff)}

Intervals resample held-out countries 500 times from stored predictions, without refitting. They omit model-selection uncertainty and do not resolve repeated incidents. Balanced accuracy is macro recall over six causes, with abstentions incorrect. Macro precision/F1 exclude abstain as a true target category. Country-weighted accuracy gives equal weight to each labeled country.

Silhouette uses Euclidean distances in the transformed input space (higher is more separated). BetaCV is mean within-cluster pair distance divided by mean between-cluster pair distance (lower is more separated). Stability is mean adjusted Rand agreement across five refitted 80% subsamples. AMI compares fitted cluster membership with the known-label subset and adjusts for chance; it is a descriptive association statistic, not held-out prediction accuracy.
""")
add("D. Cause-specific performance",f"""
The six-category evaluation is primary. Precision/recall denominators and support are retained even for rarely predicted causes. Macro metrics prevent the largest cause category from hiding minority failures.

{t(per)}

Confusion matrices include a separate abstention column. A supplementary three-category view (exams, cable-cut, other) is in grouped_three_category_metrics.csv. It is not a replacement for the six-category evaluation. Source causes have selective documentation and country concentration; low minority support limits estimates.

Timing models identify exams most successfully: precision **83.7–90.7%**, recall **92.3–100%**. Their cable-cut precision is **63.2–75.0%** and recall **42.9–85.7%**. No configuration establishes comparable evidence for all four other causes. In particular, high overall accuracy must be read alongside six-class balanced accuracy and the two- and three-example power/maintenance supports.
""")
add("E. Temporal feature ablation",f"""
Ward and complete linkage compare signals alone, plus log documented duration, cyclic start hour, recurrence, and all timing. All 512 observations and k=8 are fixed. Five 80% subsamples refit preprocessing. Temporal dimensions are not tuned by held-out outcomes.

{t(ab[['algorithm','configuration','silhouette','beta_cv','stability','cause_ami','shutdown_ami',
       'accuracy','balanced_accuracy','macro_f1','coverage','delta_accuracy','delta_ci_low','delta_ci_high']])}

Branch preservation appears in ablation_branch_preservation.csv. Prior half-temporal-weight results remain available in results/comparative_clustering/temporal_weight_sensitivity.csv. Correlation of documented duration with signal run lengths can cause redundant emphasis. A favorable ablation is exploratory rather than an independent feature-selection validation.

Complete linkage improves from **18.3%** signal-only accuracy to **46.5% with duration**, **52.1% with start hour**, and **35.2% with recurrence**. Adding everything reduces it to **21.1%**. Ward's additions remain low at **21.1%, 15.5%, 14.1%**, versus **11.3%** signal-only. No addition beats the temporal-only comparator. These changes reflect altered clustering geometry, not additive predictive effects. duration_spearman_correlations.csv quantifies redundancy with sustained-drop durations. The broader half-weight sensitivity is supplementary and was not used to choose an optimal weight.

Documented duration has Spearman correlation **.720 with AP sustained-drop duration** and **.303 with BGP sustained-drop duration**. Therefore adding documented duration partly repeats existing AP timing information; the two variables are still distinct definitions. This correlation alone does not establish why a particular partition improves or deteriorates.
""")
stats=s.read("signature_feature_statistics.csv")
add("F. Outage signature characterization",f"""
Original-unit feature medians and interquartile ranges are saved for confirmed target causes, all complete-signal branch members and observations outside each branch. These have distinct denominators. A large mostly unknown branch is not a verified cause profile.

{t(branches)}

Confirmed-target feature distributions:

{t(stats[stats.group.eq('confirmed_target')][['cause','feature','n','median','q25','q75','countries','country_days']])}

Confirmed exams have median typical BGP/AP drops **95.35%/96.66%**, sustained-drop lengths **210/210 minutes**, overlap **1.0**, documented duration **3.58 hours**, and local start hour **05:00**. The BGP drop IQR is wide (**24.75–96.92%**), so near-total routing loss does not characterize every exam example. Labels come from Syria, Iraq and Tajikistan.

Confirmed cable cuts have median typical BGP/AP drops **9.74%/19.46%**, deepest sustained AP drop **29.18%**, BGP/AP sustained durations **0/105 minutes**, and overlap **0**. Documented duration has median **3.875 hours** and IQR **3.50–4.85**. A zero sustained BGP duration means the signal did not meet the chosen drop/run definition, not necessarily that no impact occurred.

At complete-signal k=8 the exam branch contains **54 observations**, **22/22 confirmed exams**, and **32 unknowns**: confirmed-label coverage **40.7%**, target capture **56.4%**, enrichment **1.82×** against the confirmed-cohort exam proportion. The cable branch has **225 observations**, **11 cable cuts among 14 confirmed labels**, **211 unknowns**, **6.2% label coverage**, **78.6% capture** and **3.98× enrichment**. See branch_characterization.csv for all algorithms, exact cause/country compositions and country-day counts. These enrichment ratios are descriptive, using the same labels that identify the branches.

Cable cuts can cause greater probing degradation than routing visibility loss, but this is a plausible interpretation of a heterogeneous candidate group rather than a universal physical mechanism. Neither a branch median nor a high confirmed purity establishes a verified cause for its unknown majority.

Representative traces prioritize distinct country-days and geographic diversity. Full-scale panels use 0–130% signal axes and documented UTC boundaries. BGP normalization uses a 24-hour pre-event median and AP seven days; baseline numeric coverage must reach 80%. Ten-minute bins require complete native samples. No interpolation bridges gaps.

Aggregate elapsed-time profiles show median, IQR and actual observation counts for confirmed target causes, all branch members and outside observations. Durations vary, so aggregate plots align onset only. Country-day proxies cannot verify independence. No new API retrieval or historical cause investigation was performed.

The stricter cached-trace baseline check passes **508/512 observations for each signal**; four lack sufficient numeric baseline coverage. This visualization restriction does not remove observations from the already finite engineered-feature cohort. Representative traces use distinct documented UTC dates as well as prioritizing different countries, avoiding same-day cross-country examples as apparently independent incidents. All-cluster standardized profiles, label-coverage counts and exact per-cluster statistics are provided separately.
""")
add("G. Cross-algorithm consistency",f"""
Branches use prespecified evidence: >=3 confirmed target examples and >=70% target purity; maximize hits, then purity, then smallest cluster ID. This descriptive branch identification uses the evaluated labels. Pairwise overlap is independently calculated from event IDs:

{t(overlap)}

Exact one-, two- and three-algorithm membership composition is in shared_membership_causes.csv and membership_patterns.csv. Agreement in medians, agreement on the same observations and independent cause verification are different claims.

Predeclared complete-signal cuts 5, 8 and 14:

{t(s.read('neighboring_cuts.csv'))}

IDs are meaningful only within their own fitted partition. Membership Jaccard and exact intersections/unions establish correspondence without assuming IDs match.

For signals alone, exam pairwise Jaccard spans **0.638–0.931**; all three algorithms share **37 observations**, including **20 confirmed exams and 17 unknowns**, all from Syria. Cable pairwise Jaccard spans **0.635–0.774**. Their three-way intersection contains **129 observations**, only **three confirmed labels**, including **two cable cuts**; broad membership agreement is therefore not independent cause evidence. Exact geographic composition is in shared_membership_geography.csv.

The complete exam branch is identical at cuts 8 and 14 (54 members); cut 5 merges it into 146 members with 38/45 confirmed exams. Cable membership contracts from 308 at cut 5 to 225 at cut 8 and 181 at cut 14, capturing respectively 13, 11 and 8 confirmed cable cuts. These are complementary views of the same hierarchy, not independently optimized cuts.
""")
sel=select[select.method.eq("agreement")]
add("H. Selective cause inference",f"""
Evaluate all three thresholds: at least one, at least two and all three algorithms. If both exam and cable thresholds pass, abstain on both. Do not optimize the threshold using held-out labels.

Descriptive full-cohort branch agreement:

{t(sel[sel.phase.eq('descriptive')][['configuration','cause','threshold','flagged','confirmed','unknown',
    'precision','recall','f1','coverage','abstention','countries','conflicts']])}

Country-held-out branch agreement:

{t(sel[sel.phase.eq('heldout')][['configuration','cause','threshold','flagged','confirmed','unknown',
    'precision','recall','f1','coverage','abstention','countries','precision_ci_low','precision_ci_high','conflicts']])}

Each held-out branch uses training labels only under the same deterministic evidence rule. Held-out coverage describes observations in countries with existing confirmed labels. Precision is among selectively confirmed flagged examples; it cannot establish precision on unknown members. A blank precision means no confirmed flagged observations.

Individual algorithms are retained alongside agreement rows in selective_metrics.csv. Country-weighted descriptive precision is supplementary. GMM probability thresholds 0, .8 and .95 are checked in gmm_confidence_sensitivity.csv; these are component probabilities.

The held-out denominator is **283 observations across 30 labeled countries**, including all 71 confirmed causes and 212 unknowns; 229 observations in countries without confirmed causes have no evaluable cause holdout in this protocol. Individual country-weighted precision, confirmed-flag countries, target-hit countries and confirmed-label coverage are recorded in selective_metrics.csv; selective_observation_decisions.csv permits every threshold decision to be audited.

Signal-only cable thresholds one/two/three flag **102/73/25 observations**, with precision **9/13=69.2%, 6/7=85.7%, undefined** and recall **64.3%, 42.9%, 0%**. Two-vote precision's country-bootstrap interval is **50–100%**. Signal-only exam one-vote precision is **1/4=25%**, recall **1/39=2.6%**; two/three votes flag no confirmed exams. This sharply contrasts with descriptive branch purity.

Temporal one-vote agreement yields exam precision **33/37=89.2%**, recall **33/39=84.6%**; cable precision **13/16=81.3%**, recall **13/14=92.9%**. Two votes increase exam precision to **26/28=92.9%** while lowering recall to **66.7%**; cable recall falls to **35.7%**. Three votes have almost no supported coverage. There is no consistent benefit to requiring all three algorithms. These thresholds are compared without declaring one independently validated optimum.

Country bootstrap intervals resample existing labeled countries; intervals of 100–100% based on a single contributing country are degenerate conditional summaries, not evidence of certainty. GMM .95 confidence filtering reduces signal-model accuracy from **35.2% to 21.2%**, while temporal accuracy changes from **74.6% to 76.9%** with fewer retained examples. Confidence is neither calibrated cause probability nor a reliable general improvement.

Unlabeled candidates are saved separately with original blank/unconfirmed causes, agreement votes and original features. They are flags for future investigation, not successfully classified outages.
""")
add("I. Geographic confounding and limitations",f"""
The 71 confirmed observations retain only one cause category within each labeled country. Thus within-country label permutations cannot separate cause from geography. Cross-algorithm agreement does not resolve that limitation.

Observation- and country-weighted metrics can differ. country_specific_performance.csv identifies which countries contribute successes and failures. The prior country-removal and IR/IQ/SY-exclusion refits remain in results/comparative_clustering/geographic_and_overlap_sensitivity.csv. Those refit sensitivities differ from genuine held-out prediction, which is explicitly implemented here.

The cohort has **80 countries**, but confirmed causes occur in only **30**. Namibia's country code `NA` is preserved as a string; counting it as missing would incorrectly give 29. Exams comprise **39/71 confirmed observations in only three countries**, including 21 Syrian and 17 Iraqi records. Cable cuts have 14 observations in ten countries. Generic technical has nine, government ordered four, maintenance three and power outage two. None of these 30 countries has more than one confirmed cause category.

Timing-only country-weighted accuracy is **47.7% Ward, 46.7% complete and 52.9% GMM**, substantially below their 70–75% observation-weighted accuracy. Removing Iran, Iraq and Syria in the prior refit experiment reduces signal cause AMI to **.136 Ward, .156 complete and .045 GMM**, from **.384, .444 and .325**. The present heldout_country_exclusion_sensitivity.csv instead rescored stored holdout predictions after excluding heavily represented countries; it does not claim an additional independent refit. Confirmed-label distribution is shown in confirmed_label_coverage.png.

Overlapping observations, recurring exam seasons, selective labeling and missing incident IDs can overstate independence. Five subsamples and country bootstrap intervals are descriptive and broad. Some causes have only two or three observations. No new historical labeling is attempted.
""")
# Exact numerical comparisons generated from actual outputs.
timing=ev[ev.configuration.eq("temporal")].set_index("algorithm")
signal=ev[ev.configuration.eq("signal")].set_index("algorithm")
combined=ev[ev.configuration.eq("combined")].set_index("algorithm")
add("J. Answers to the primary research questions",f"""
1. Network measurements reveal candidate recurring exam/cable-cut patterns across algorithms; they do not independently verify causes.
2. Exams and cable cuts have the strongest interpretable support in these six-category labels. Other causes are sparse and heterogeneous.
3. Membership intersections above quantify algorithmic agreement, which varies from similarity of feature medians.
4. Individual duration and start-hour additions improve complete-linkage held-out assignment more than recurrence, but adding every dimension is worse. Ward receives only small improvements. Duration and recurrence are retrospective and do not establish real-time attribution.
5. Held-out accuracy (signal / temporal / combined) is Ward {signal.loc['ward','accuracy']:.3f} / {timing.loc['ward','accuracy']:.3f} / {combined.loc['ward','accuracy']:.3f}, complete {signal.loc['complete','accuracy']:.3f} / {timing.loc['complete','accuracy']:.3f} / {combined.loc['complete','accuracy']:.3f}, GMM {signal.loc['gmm','accuracy']:.3f} / {timing.loc['gmm','accuracy']:.3f} / {combined.loc['gmm','accuracy']:.3f}. Check minority recall, country weighting and paired intervals before interpreting any improvement.
6. Selective suggestions can prioritize a subset for future review, but require abstention and independent evidence.
7. Agreement thresholds trade recall/coverage against confirmed precision. The same threshold need not improve both causes; descriptive and held-out tables are separate.
8. Descriptive association and retrospective characterization are defensible. General-purpose attribution and precision on unknown observations remain unvalidated.
9. Broader blinded labels, multiple causes per country, independent incident grouping and a frozen external test cohort are required.
""")
add("K. Recommended final research methodology","""
Present the country-level seven-signal hierarchy as the core signature experiment, with both Ward and complete linkage showing sensitivity to linkage. Use the fixed-eight view and predeclared neighboring cuts. Add GMM as a complementary check on memberships, and temporal/combined models as controlled extensions.

Use the nine-model held-out table together with per-cause metrics and the majority baseline. Prefer interpretations that survive changes of algorithm and are supported across countries, while explicitly disclosing country concentration. No universal best algorithm is established by one metric.

Presentation figures should include the model comparison, confusion matrices, timing ablation, geographically varied traces, aggregate median/IQR/count profiles and membership overlap. Precision-recall-coverage plots must identify descriptive versus held-out denominators. Unknown flags are candidates for historical review rather than discoveries.
""")
add("L. Future research","""
Freeze the model, feature definitions, branch-selection procedure and agreement thresholds before new investigation. Sample previously unresolved events both inside and outside candidate clusters. Use blinded historical review where feasible, geographic diversity and multiple causes within countries. Establish incident IDs and separate repeated observations. Reserve countries/incidents as an external evaluation set and retain unsuccessful investigations as unknowns.

This historical investigation is explicitly deferred. No candidate suggestions were incorporated into source labels.
""")
files="\n".join("- "+p.relative_to(s.ROOT).as_posix() for p in sorted(s.OUT.glob("*")) if p.is_file())
notebooks="\n".join("- "+p.relative_to(s.ROOT).as_posix() for p in sorted((s.ROOT/"notebooks/final_clustering_evaluation").glob("*.ipynb")))
figures="\n".join("- "+p.relative_to(s.ROOT).as_posix() for p in sorted(s.FIG.glob("*.png")))
support="\n".join("- "+p.relative_to(s.ROOT).as_posix() for p in sorted((s.ROOT/"notebooks/final_clustering_evaluation").glob("*.py")))
add("M. Artifact index",notebooks+"\n\n"+support+"\n\nnotebooks/final_clustering_evaluation/README.md provides execution order. The runner also validates saved artifacts; results/final_clustering_evaluation/verification_checks.csv records those checks.\n\n"+files+"\n\n"+figures+"""

Share the summary, evaluation.csv, per_cause_metrics.csv, temporal_ablation.csv, membership_overlap.csv and selective_metrics.csv first. Final observation-level folds live in results/final_clustering_evaluation/fold_cache_unique_majority/; fold_cache/ retains preliminary alphabetical results solely for audit. Full trace measurements and candidate flags are retained separately for inspection. Long-form candidate rows can repeat one event across configurations and thresholds; they are not counts of distinct newly identified causes.
""")
(s.OUT/"FINAL_CLUSTERING_EVALUATION_SUMMARY.md").write_text(
    "# Final clustering evaluation and selective cause suggestions\n\n"+"\n\n".join(sections)+"\n",encoding="utf8")
print("Final summary generated",flush=True)

