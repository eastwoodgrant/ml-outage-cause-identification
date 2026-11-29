"""Targeted revision of the already-reviewed Markdown, retaining reference details."""
from pathlib import Path
import sys,copy,json,subprocess
import pandas as pd
from deck_source import read_slides

R=Path(sys.argv[1]).resolve();MD=R/'docs/slides_final_draft.md'
BASELINE=R/'docs/archive/slides_final_draft_before_powerpoint_rebuild_2026-11-28.md'
old={s['number']:s for s in read_slides(BASELINE)}
F='results/final_clustering_evaluation/';C='results/comparative_clustering/';P='results/figures/final_presentation_updated/';N=P+'rebuild_2026_11_28/'
def frame(path):return pd.read_csv(R/path,keep_default_na=False)
def table(x):
    return '\n'.join(['| '+' | '.join(x.columns)+' |','| '+' | '.join(['---']*len(x.columns))+' |']+
        ['| '+' | '.join(str(v) for v in row)+' |' for row in x.itertuples(index=False,name=None)])
def im(name,alt,caption,new=True):return f'![{alt}](../{N if new else P}{name})\n\n*{caption}*'
def resimage(path,alt,caption):return f'![{alt}](../{path})\n\n*{caption}*'
main=[copy.deepcopy(old[str(i)]) for i in range(1,7)]
main += [copy.deepcopy(old[str(i)]) for i in [8,9,10]]
main += [copy.deepcopy(old['B1'])]+[copy.deepcopy(old[str(i)]) for i in range(11,16)]
for i,s in enumerate(main,1):s['number']=str(i)
def put(i,**kwargs):main[i-1].update(kwargs)
put(3,visual=im('wide_dataset_funnel.png','Dataset funnel: 7183 original, 4915 engineered, 632 country, 512 common and 71 confirmed observations',
'Experimental data. Nested subsets distinguish full preparation from the common complete-feature cohort.'))
put(4,visual=im('wide_label_coverage.png','Cause distribution and separate named-cause and strict binary-label coverage among the same 512 observations',
'Experimental data. Named causes: 71 confirmed/441 unknown. Binary target: 92 positive/31 negative/389 unknown.'))
put(5,visual=im('wide_seven_features.png','Conceptual signal-feature illustration showing relative loss, deepest sustained loss, depressed runs and overlap',
'Conceptual illustration only. Seven signal dimensions; the timing block adds local-hour sine/cosine, recurrence and log documented duration.'))
put(6,content='''- Ward, complete linkage and GMM compare signal, temporal and combined features.
- Same 512 country observations and eight clusters/components in every principal comparison.
- All training-country fitting excludes the entire held-out country.
- Earlier binary scope comparisons motivated the country focus.

**AI disclosure:** Michael used Codex; Grant used Claude Code. Code and claims require source checks.''',
visual=im('country_heldout_workflow.png','Conceptual country-held-out workflow: train on other countries, exclude Iraq, map clusters with training labels, assign and evaluate Iraq',
'Conceptual procedure, not an extra result. Cause labels interpret fitted training clusters; they are not clustering inputs.'),
delivery='We compare three algorithms across signals, timing and their combination on the same 512 observations. Eight is a common exploratory comparison point. In the diagram, all Iraqi observations are held out. Other countries supply the scaler and clusters, then confirmed training labels supply provisional cause mappings. We apply that fitted system to Iraq and evaluate only its confirmed causes. This is a stricter geographic transfer test than splitting individual observations.',
sources=old['6']['sources']+['results/clustering_report.md','results/protocol_comparison.md'])
main[5]['notes']+='''

The earlier scope experiment used eleven signal-shape features, 552 country rows/126 binary labels versus 4,098 mixed-scope rows/222 binary labels. Its stronger country-level binary AMI motivated the scope choice; it was not rerun as the final 512-row cause experiment. See backup B14. No conclusion that region/ASN data lack useful structure follows.

Country-held-out evaluation is illustrated conceptually with Iraq. Labels only establish post-fit training-cluster cause mappings. Every observation from the held-out country is absent from fitting, even if its cause is unknown. Ordinary observation-level random splitting can place recurring or country-specific behavior in both sets. Holding out countries is more demanding but does not eliminate all confounding or incident dependence. The fixed-eight and branch rules followed exploratory development; this is not a preregistered external test.
'''
put(7,title='Discovery of Cause-Associated Outage Groups')
put(7,visual=im('wide_eight_cluster_tree.png','Saved complete-linkage tree truncated at eight groups, with candidate exam and cable branches',
'Experimental data. Cluster ID and membership count label each leaf. Candidate names do not verify unknown member causes.'))
main[6]['notes']+='''

Complete linkage is an illustrative exploratory choice: at eight signal clusters it has silhouette .353 and confirmed-cause AMI .444, above Ward .329/.384 and GMM .282/.325. GMM instead has the highest observed subsampling stability (.752 vs Ward .596 and complete .566). Thus complete is useful for descriptive signature interpretation, while Ward and GMM supply complementary evidence. This is not independently validated optimal-model selection. Slide 10 and backup B2 retain the full comparison.
'''
put(8,title='Recurring Network Signal Signatures')
put(8,visual=im('wide_confirmed_aggregate.png','Confirmed-cause median BGP and Active Probing profiles with interquartile shading',
'Experimental data. Shading is IQR. Per-bin support is 39 exams and 13 cable cuts; cause-feature supports are 39 and 14. Both signals use the same vertical scale.'))
main[7]['notes']=main[7]['notes'].replace('so this experiment does not establish performance at alert onset.','so this experiment does not establish performance at alert onset.')
main[7]['notes']+='''

Availability distinctions: 508/512 observations pass each signal's cached baseline rule, but that does not guarantee a valid value in every plotted bin. In the saved confirmed-target aggregate table, available counts happen to remain 39 for exams and 13 for cable cuts at every plotted bin for both signals. Those constant per-bin counts were checked directly. They differ from the feature-statistic supports of 39 and 14.
'''
put(9,title='Geographic Variation in Outage Behavior',content='''- A documented cause can produce different measurement behavior across countries.
- Displayed Syrian exams show deeper joint losses than the Iraqi and Tajik examples.
- Walkthrough: baseline, onset, signal changes, documented end and engineered features.
- Plausible infrastructure or implementation differences need independent documentation.''',
visual=im('three_country_exam_walkthrough.png','Three confirmed exam observations from Syria, Iraq and Tajikistan, aligned to their own documented onset',
'Experimental data. Identical signal scales; blue BGP and orange Active Probing. Shading and dashed lines mark documented intervals. Additional cable examples remain in backup B7.'),
delivery='Use Iraq on June 1 as a short walkthrough. The pre-event baseline is near one hundred. At the documented onset, probing falls further than BGP. The documented interval lasts about four hours twenty minutes. Its engineered typical drops are about thirty-five percent BGP and sixty-six percent probing. Compare the deeper Syrian example and the partial Tajik example. These are technical differences associated with the same documented cause; their mechanisms are not established by the curves.')
main[8]['notes']+='''

The actual Iraq event 612072a4abaf-r3763 has typical relative drops 34.611399% BGP and 66.497031% AP, longest depressed runs 210 and 240 minutes, overlap .916667, and documented duration 4.333333 hours. Use these to link the plotted baseline, onset, signal changes, documented end and derived features. BGP/probing restoration need not align exactly with the documented end. These are event-window summaries, not instant alert-onset features. Additional confirmed cable examples from Bolivia, Djibouti, Egypt and Madagascar remain available in backup B7. Plausible infrastructure or implementation differences are hypotheses, not confirmed mechanisms. Transition to main slide 10, which checks whether different algorithms share the same individual observations.
'''
ev=frame(F+'evaluation.csv');signal=ev.query("configuration=='signal'").set_index('algorithm').loc[['ward','complete','gmm']]
metric=signal[['silhouette','stability','cause_ami']].copy().map(lambda x:f'{x:.3f}').reset_index()
metric.columns=['Algorithm','Silhouette','Stability','Cause AMI'];metric.Algorithm=['Ward','Complete','GMM']
put(10,title='Cross-Algorithm Consistency of Outage Signatures',content='''- Jaccard compares shared outages with all distinct outages in either branch.
- Ward/complete examination branches share nearly identical membership.
- Algorithmic consistency does not independently establish cause validity.''',
visual=im('compact_signal_jaccard.png','Six signal-only membership Jaccard similarities for exams and cable cuts',
'Experimental data. A value of one means identical membership; zero means no shared observations when both qualifying branches exist.')+
'\n\n**Signal-only models at eight clusters/components**\n\n'+table(metric)+
'\n\n*Experimental data. Silhouette/stability describe geometry and refit agreement; cause AMI is descriptive agreement on 71 labels, not held-out accuracy.*',
delivery='Jaccard counts the outages shared by two branches relative to all distinct outages in either. Ward and complete overlap at point nine three one for exams. Complete and GMM overlap at point seven seven four for cable cuts. Complete has the strongest observed signal-only silhouette and cause AMI, while GMM is most stable under subsampling. These are complementary strengths. The three-way exam intersection is entirely Syrian, so consistency does not establish geographic generalization.',
sources=[F+'membership_overlap.csv',F+'membership_patterns.csv',F+'shared_membership_geography.csv',F+'evaluation.csv',C+'model_summary.csv'])
main[9]['notes']+='''

The displayed fixed-eight signal-only metrics are Ward .329 silhouette/.596 stability/.384 AMI, complete .353/.566/.444 and GMM .282/.752/.325. Silhouette describes fit to one's cluster relative to neighboring clusters. Stability measures consistency under subsampling and refitting. AMI adjusts cluster-label agreement for chance. Complete is emphasized illustratively for descriptive association and an interpretable tree; GMM has the strongest stability. No universal winner is established.

All 37 observations shared by the three exam branches originate from Syria. Independent documentary evidence is still necessary for currently unknown causes. Exploratory branch interpretation and model choices preceded the final fixed-eight holdout comparison.
'''
timing=ev.query("configuration=='temporal'").set_index('algorithm').loc[['ward','complete','gmm']]
weighted=timing[['accuracy','balanced_accuracy','country_weighted_accuracy']].copy().map(lambda x:f'{x*100:.1f}%').reset_index()
weighted.columns=['Timing model','Overall','Balanced','Country weighted'];weighted['Timing model']=['Ward','Complete','GMM']
put(11,content='''- Timing-only overall accuracy: **70.4–74.6%**.
- Balanced accuracy: **35.4–41.4%**; country-weighted accuracy: **46.7–52.9%**.
- Lower cause- and country-weighted scores qualify the overall result.''',
visual=im('nine_heldout_accuracies.png','Corrected cause accuracy for all nine configurations, with the training-majority baseline',
'Experimental data. All accuracies evaluate 71 confirmed causes in 30 held-out countries. Abstentions count as errors.')+
'\n\n**Timing-only weighting comparison**\n\n'+table(weighted)+'\n\n*Overall weights observations equally; balanced accuracy weights six causes equally; country-weighted accuracy weights 30 labeled countries equally.*',
delivery='The procedure on slide six gives these corrected results on the same 71 confirmed causes. Timing-only accuracy is seventy to seventy-five percent, above the fifty-five-percent training-majority reference. But averaging equally across causes gives only thirty-five to forty-one percent. Averaging equally across countries gives forty-seven to fifty-three percent. Repeated exams in a few countries influence the overall score. The evaluated combined spaces did not improve on timing, and these results do not establish a general cause classifier.')
main[10]['notes']+='''

Weighting definitions: overall accuracy weights the 71 confirmed observations equally. Balanced accuracy is the mean recall of the six named cause classes. Country-weighted accuracy first averages correctness within each of the 30 labeled countries, then weights those country averages equally. Exact temporal triples are Ward 70.4/35.4/47.7%, complete 73.2/41.4/46.7%, and GMM 74.6/37.5/52.9%. Each is a different summary of the same corrected predictions.

Both signal-only and timing-based configurations are retrospective: event medians, sustained losses, overlap and total documented windows require observing outage behavior over time. Duration and forward-looking recurrence add further hindsight. The final comparisons followed exploratory development and are not a fully independent preregistered evaluation. Country holdouts do not resolve all geographic confounding or incident dependence.
'''
put(12,title='Temporal Context and the Supervised Comparison',content='''- Signals describe **how** routing visibility and reachability change.
- Timing describes **when**, recurrence and duration, and may align scheduled disruptions.
- Earlier supervised shutdown models provide complementary evidence for timing.''',
visual=im('compact_supervised_auc.png','Earlier country-held-out random forest ROC AUC: 0.620 signal shape, 0.901 timing and 0.824 combined',
'Earlier experimental data, separate binary shutdown task: 126 labels (95 positive/31 negative), eleven signal-shape features. ROC AUC is not six-cause accuracy.'),
delivery='Signals describe how an outage appears technically, while timing supplies schedule and duration context. Those can complement each other even though the tested combined clustering spaces did not improve cause assignment. Here Grant’s earlier random forest addresses a different binary shutdown question. Its AUC is point six two zero for signal shape, point nine zero one for timing and point eight two four combined, on 126 labels. This complements the clustering evidence; it is not another multiclass accuracy result.')
main[11]['notes']+='''

The detailed complete-linkage temporal ablation is retained in backup B5: signals 18.3%, +duration 46.5%, +local hour 52.1%, +recurrence 35.2%, +all temporal dimensions 21.1%, and timing only 73.2%. Individual additions can help without an all-feature combination being best. These tested geometries do not prove that measurements inherently harm inference.

All principal configurations are retrospective, including signal-only features. Signal event medians, deepest sustained losses and overlap require event-window observations. A real-time system would require separately frozen partial-window definitions and prospective testing. No such new model is developed here. The supervised plot has its own ROC AUC axis and uses the earlier eleven-signal-feature set, not the final seven. Cross-era transfer remains in backup B9 with its original cohorts and caveats.
'''
put(13,title='Selective Cause Suggestions',content='''- **6/7 confirmed flags** were cable cuts: **85.7% precision**.
- **6/14 known cable cuts** were flagged: **42.9% recall**; eight were missed.
- The 73 flags include **66 unknown causes**, whose correctness is unvalidated.''',
visual=im('two_vote_flag_composition.png','Two-vote cable suggestion composition: six confirmed cable cuts, one other confirmed cause and sixty-six unknown causes',
'Experimental data. Signal-only country-held-out suggestions; 283 evaluated observations in 30 labeled countries. Precision evaluates seven confirmed flags, not all 73 flags.')+
'\n\n**Conceptual rule:** features; three model assignments; training-qualified branch votes; agreement threshold; suggestion or abstention. Detailed thresholds and workflow are retained in the notes and backup B1.',
delivery='We can also ask for suggestions on a subset and abstain elsewhere. An algorithm votes only when its assigned training branch has enough confirmed target evidence. At two-vote signal agreement, six of seven confirmed flags are cable cuts. We find six of fourteen known cable cuts and miss eight. The 73 flags also include 66 unknown causes, so the observed precision cannot be applied to that majority. Two votes is a promising evaluated choice, not a validated optimum.')
main[12]['notes']+='''

This two-vote configuration is promising within the evaluated set, not an independently validated optimum. Precision is correct target labels divided by confirmed flags; recall is flagged target labels divided by all confirmed target examples. Country-bootstrap precision is 50–100%. Three-vote precision is undefined because none of its 25 flags has a confirmed cause. The original all-threshold figure remains available in backup B1.
'''
main[13]['notes']+='''

Evidence levels are distinct: we find robust behavioral groups, describe their associations with existing cause labels, evaluate transfer to held-out countries, and defer independent historical verification of unknown observations. Retrospective limitations apply to both signal-only and timing features. Reliable general-purpose cause attribution has not been established.
'''
main[13]['visual']=im('compact_country_confounding.png','Confirmed cause observations by country, emphasizing Syria and Iraq',
'Experimental data. Seventy-one confirmed observations span thirty of eighty countries. No labeled country contains multiple confirmed cause categories.')
put(15,title='Conclusions and Future Research',content='''- Unsupervised clustering reveals recurring network signatures associated with documented causes.
- Exams and cable cuts show candidate patterns across algorithms.
- Temporal characteristics support stronger retrospective cause assignment in the tested models.
- Selective signal suggestions can prioritize outages for further investigation.
- Independent historical validation is necessary for reliable individual cause attribution.''',
delivery='We found useful recurring behavioral signatures and tested what they can support. Exams and cable cuts show candidate patterns across algorithms. Timing performs better for the retrospective cause-assignment comparisons, while signal agreement can prioritize follow-up investigations. We did not establish reliable general-purpose cause attribution. Frozen rules, blinded historical review, diverse countries and independent incidents are the next validation step. Measurements can suggest a hypothesis; documentary evidence establishes an individual outage cause.')
times=[20,45,50,50,50,65,60,60,65,65,75,65,75,50,35]
presenters=['Grant','Grant','Michael','Grant','Michael','Grant','Michael','Michael','Michael','Michael','Grant','Grant','Michael','Grant','Both']
for s,t,p in zip(main,times,presenters):s.update(seconds=t,presenter=p)
assert sum(times)==830

backup=[copy.deepcopy(old['B'+str(i)]) for i in range(1,14)]
allmetrics=ev[['algorithm','configuration','silhouette','stability','cause_ami','shutdown_ami']].copy()
for col in ['silhouette','stability','cause_ami','shutdown_ami']:allmetrics[col]=allmetrics[col].map(lambda x:f'{x:.3f}')
allmetrics.columns=['Algorithm','Features','Silhouette','Stability','Cause AMI','Shutdown AMI']
backup[1]['visual']='**Fixed-eight comparison of all nine configurations**\n\n'+table(allmetrics)+'\n\n*Experimental data. Same 512 observations; cause AMI uses 71 labels, shutdown AMI uses 123 known binary labels.*'
backup[2]['visual']=im('signal_gmm_bic.png','Signal-only GMM BIC curves by covariance form',
'Experimental data. Compare within the same feature space. Component probabilities remain membership confidence, not cause confidence.')
backup[3]['visual']=im('temporal_per_cause.png','Temporal-only precision and recall for all six causes across the three algorithms',
'Experimental data, supports 39/14/9/4/3/2. Full F1 values remain in the notes and source tables; the separate confusion backup is B15.')
backup[4]['visual']=im('complete_temporal_ablation.png','Readable complete-linkage feature-group ablation with a temporal-only comparator',
'Experimental data, accuracy on 71 labels. All Ward/complete metrics remain in the notes.',False)
backup[5]['visual']=im('neighboring_cut_memberships.png','Candidate branch membership, label support and overlap at complete cuts five, eight and fourteen',
'Experimental data from the same stored hierarchy. The eight-cut tree is shown on main slide 7.')
backup[6]['visual']=im('four_country_cable_readable.png','Documented cable-cut traces from Bolivia, Djibouti, Egypt and Madagascar',
'Experimental data; the original full aggregate group comparisons remain available in the source figure.')
backup[10]['visual']=im('compact_country_confounding.png','Confirmed country-by-cause distribution with dominant Syrian and Iraqi exam counts',
'Experimental data. Rescoring country holdouts and refitting after country removal remain distinct sensitivity analyses.')
backup[11]['content']+='\n- The missing upstream feature builder limits end-to-end feature reconstruction.'
backup[11]['notes']=backup[11]['notes'].replace('This presentation revision conducts no new fitting or historical labeling and preserves the PPTX/build script.',
    'This revision conducts no new fitting or historical labeling. It rebuilds the editable PPTX and its generation script while preserving historical copies.')
backup[12]['title']='Spring 2027: Independent Historical Validation'
backup[12]['content']='''- Can frozen signatures prioritize independently confirmed causes across countries and incidents?
- Freeze models and branch rules; blind candidate and comparison investigations.
- Seek geographic diversity and several confirmed causes within countries.
- Establish incident IDs and reserve an external evaluation cohort.'''
scope=copy.deepcopy(old['7']);scope.update(number='B14',title='Earlier Geographic Scope Comparison',seconds=50,presenter='Grant');backup.append(scope)
conf=copy.deepcopy(backup[3]);conf.update(number='B15',title='Complete / Timing: Cause Confusion Matrix',seconds=45,presenter='Grant',
    content='''- All 71 confirmed observations contribute; abstentions count as incorrect.
- Minority-cause supports remain small.
- The abstention column preserves unsupported predictions.''',
    visual=im('complete_timing_confusion.png','Complete-linkage temporal-only six-cause confusion matrix including abstentions',
        'Experimental data. Tech = generic technical; Gov = government ordered; Maint = maintenance.'))
backup.append(conf)
diag=copy.deepcopy(backup[1]);diag.update(number='B16',title='Signal-Space Cut Diagnostics',seconds=45,presenter='Michael',
    visual=im('signal_cut_diagnostics.png','Signal-only silhouette and descriptive cause AMI across cuts or component counts',
        'Experimental data. GMM diagonal covariance is fixed in this diagnostic; dashed line marks eight. Label-based peaks are exploratory, not held-out accuracy.'))
backup.append(diag)
selective=copy.deepcopy(old['13']);selective.update(number='B17',title='Selective Suggestions: All Agreement Thresholds',seconds=60,presenter='Michael')
selective['visual']='''**Conceptual workflow:** signal features; three model assignments; training-qualified cause-branch votes; threshold; suggestion or abstention.

| Agreement | Precision on confirmed flags | Recall of known cable cuts | Flags |
| --- | --- | --- | --- |
| At least 1 | 9/13 = 69.2% | 9/14 = 64.3% | 102 |
| At least 2 | 6/7 = 85.7% | 6/14 = 42.9% | 73 |
| All 3 | Undefined: 0 confirmed flags | 0/14 = 0% | 25 |

*Experimental table; conceptual procedure. Country-held-out signal-only cable suggestions, coverage denominator 283. Unknown flags do not establish correct cause assignments.*'''
backup.append(selective)
slides=main+backup

# Correct obsolete slide references and add common prospective-use qualification.
for s in slides:
    s['notes']=s['notes'].replace('Hand over to Grant for the harder test: assigning provisional causes in unseen countries.',
        'Next distinguish algorithmic consistency from geographic transfer.')
    if s['number'].isdigit() and s['number'] in ['5','12','14']:
        s['notes']+='\n\nAll principal configurations, including signal-only, depend on observing event behavior over time. These are retrospective analyses, not validated alert-onset inference.'

commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
overview=f'''# Recurring Signatures in Internet Outages

**Status:** refined presentation source for the PowerPoint rebuild, November 28, 2026. Ready for final team review and rehearsal. `scripts/12_build_deck.py` reads this Markdown directly to generate the editable local PowerPoint, embedded notes, actual slide renders and a PDF review copy.

**Team:** Michael Kolby and Grant Eastwood. **Presentation date:** December 3, 2026. **Audience:** instructor and classmates.

**Primary research question:** Can unsupervised learning identify recurring Internet outage signatures associated with underlying causes, and to what extent can network signal and temporal characteristics support outage cause inference?

**Narrative:** discovery of candidate signatures; evaluation of consistency and geographic transfer; preliminary application to selective cause suggestions. Earlier binary shutdown and supervised analyses are complementary contributions.

**Timing:** 15 main slides, **830 seconds (13:50)** estimated spoken delivery, leaving **70 seconds (1:10)** within a 15-minute slot for handoffs and delays. This is a budget, not an observed rehearsal. Longer reference notes support preparation; only delivery-focus paragraphs and selected figure explanations are intended for the timed talk. Backups B1–B17 are optional.

**Proposed roles:** Michael 425 seconds for data, features, signatures, geographic examples, algorithm consistency and selective suggestions. Grant 370 seconds for motivation, labels, comparative/held-out methodology, timing/supervised interpretation and limitations. Both share the 35-second conclusion. Assignments may be adjusted after rehearsal.

**Repository:** base/current HEAD `{commit}`. The research and presentation directories include local uncommitted additions beyond that commit. This document does not claim that all artifacts are committed. The corrected November 28 final evaluation remains authoritative for current specific-cause holdout results. Exact scientific and presentation provenance is recorded under `results/figures/final_presentation_updated/rebuild_2026_11_28/`.

**Historical versions:** [original pre-revision draft](archive/slides_final_draft_before_2026-11-28_revision.md), [reviewed Markdown before rebuilding](archive/slides_final_draft_before_powerpoint_rebuild_2026-11-28.md), and `results/archive/final_presentation_before_rebuild_2026-11-28.pptx`.

**Style:** 16:9, white background, Arial, dark text, restrained blue accent. BGP is blue and Active Probing orange. Model configurations consistently use blue/orange/purple for signals/timing/combined. Unknown labels are gray. Conceptual diagrams are explicitly identified. PowerPoint layouts may use fewer words and enlarged selected figures; all scientific details and source paths remain in the notes.

**Course requirements:** attribution, research objective, methods/AI disclosure, validation, an actual cached-data walkthrough, limitations and a Spring 2027 question are retained. Scope motivation moves into slide 6 and backup B14. AI assistance is a visible methods disclosure rather than a major scientific-results bullet.

| Slide | Topic | Presenter | Seconds |
| --- | --- | --- | ---: |
'''
overview+='\n'.join(f"| {s['number']} | {s['title']} | {s['presenter']} | {s['seconds']} |" for s in main)
parts=[overview+'\n\n**Main total: 830 seconds.**\n']
for s in slides:
    if s['number']=='B1':parts.append('\n# Backup slides\n\nOptional, outside the timed main presentation.\n')
    notes=('**Delivery focus:** '+s.get('delivery','')+'\n\n**Reference detail:**\n\n' if s.get('delivery') else '')+s['notes']
    sources='\n'.join('- `'+p+'`' for p in dict.fromkeys(s['sources']))
    parts.append(f"\n---\n\n## Slide {s['number']}: {s['title']}\n\n**Slide content**\n\n{s['content']}\n\n**Visual**\n\n{s['visual']}\n\n**Speaker notes**\n\n{notes}\n\n**Sources**\n\n{sources}\n\n**Suggested presentation time**\n\n{s['seconds']//60}:{s['seconds']%60:02d}. Presenter: {s['presenter']}."+(' Optional backup.' if not s['number'].isdigit() else '')+'\n')
parts.append('''
---

## Team review decisions

- Rehearse the 13:50 main outline, confirm handoffs, and keep the cached walkthrough within its allocation.
- Review the three findings: signature discovery, qualified retrospective evaluation and selective investigation support.
- Keep the unresolved legacy GMM discrepancy and missing upstream feature builder disclosed. Modeling is reproducible from saved inputs; complete feature reconstruction is not established.
- Retain unknown candidate labels and defer independent historical verification. No live cause probabilities are required for the talk.
''')
MD.write_text('\n'.join(parts),encoding='utf8')
print('Refined Markdown:',len(main),'main +',len(backup),'backup slides; estimated',sum(times),'seconds')
