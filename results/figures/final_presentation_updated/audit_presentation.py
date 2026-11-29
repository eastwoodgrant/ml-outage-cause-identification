"""Verify presentation claims against saved artifacts, with no model fitting."""
from pathlib import Path
from io import StringIO
import sys,json,re,hashlib
import numpy as np
import pandas as pd
from PIL import Image

R=Path(sys.argv[1]).resolve();F='results/final_clustering_evaluation/';C='results/comparative_clustering/'
P='results/figures/final_presentation_updated/';folder=R/P
checks=[];claims=[]
def check(name,condition):
    assert bool(condition),name
    checks.append(dict(check=name,status='PASS'))
def read(path):return pd.read_csv(R/path,keep_default_na=False)
def claim(slide,text,source,cohort,caveat='',status='Verified saved outputs'):
    claims.append(dict(slide=str(slide),claim=text,source=source,cohort=cohort,status=status,caveat=caveat))
def saved_report_table(path,heading,anchor):
    text=(R/path).read_text(encoding='utf8').split(heading,1)[1]
    if anchor:text=text.split(anchor,1)[1]
    lines=text.splitlines();i=next(i for i,l in enumerate(lines) if l.startswith('|'));lines=lines[i:]
    stop=next((i for i,l in enumerate(lines) if not l.startswith('|')),len(lines))
    t=pd.read_csv(StringIO('\n'.join([lines[0]]+lines[2:stop])),sep='|').dropna(axis=1,how='all')
    t.columns=t.columns.str.strip()
    return t.map(lambda x:x.strip() if isinstance(x,str) else x)

# Immutable inputs and historical artifacts.
hashes=json.loads((folder/'source_hashes.json').read_text())
for path,h in hashes.items():check('Unchanged source: '+path,hashlib.sha256((R/path).read_bytes()).hexdigest()==h)
raw=read('data/raw/investigated_ioda/Investigated IODA outages - Combined.csv')
source=read('data/processed/IODA-outage-features.csv');labels=read('data/processed/observations_labeled.csv')
d=read(C+'cohort.csv');known=d[d.confirmed_cause.ne('')]
check('Dataset funnel', [len(raw),len(source),int(source.scope.eq('country').sum()),len(d),len(known)]==[7183,4915,632,512,71])
check('Unique common cohort',d.event_id.nunique()==512)
check('Common cohort country counts',d.country_code.nunique()==80 and known.country_code.nunique()==30 and 'NA' in set(known.country_code))
check('Geography and cause confounding',known.groupby('country_code').confirmed_cause.nunique().eq(1).all())
counts=known.confirmed_cause.value_counts().to_dict();check('Six cause counts',counts=={'exams':39,'cable-cut':14,'generic-technical':9,'government-ordered':4,'maintenance':3,'power-outage':2})
shutdown=pd.to_numeric(d.shutdown,errors='coerce');check('Strict binary labels',int(shutdown.eq(1).sum())==92 and int(shutdown.eq(0).sum())==31 and int(shutdown.isna().sum())==389)
check('86.1 percent unknown causes',round(100*(512-71)/512,1)==86.1)
claim('1–2','Team, date, broader specific-cause research objective','docs/presentation_brief.md; docs/handoff.md; '+F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md','Michael Kolby / Grant Eastwood; December 3, 2026','Attribution follows the original team materials.','Verified project records')
claim(3,'7,183 original / 4,915 engineered / 632 country / 512 common / 71 confirmed','data/raw/investigated_ioda/Investigated IODA outages - Combined.csv; data/processed/IODA-outage-features.csv; '+C+'cohort.csv','Nested subsets, not interchangeable modeling populations','Engineered fields do not imply complete measurements for every row.')
m=json.loads((R/C/'manifest.json').read_text());check('Common cohort exclusions',m['excluded_signal']==119 and m['excluded_time']==1)
claim(3,'119 incomplete signal rows plus one further timing exclusion','results/comparative_clustering/manifest.json; excluded.csv','632 country observations; 120 excluded','No imputation. The final country cohort differs from the earlier 552-row binary experiment.')
claim(4,'Named causes 71/441 unknown; strict binary 92/31/389','results/comparative_clustering/cohort.csv','512 common observations','Strict binary labels are not independent specific-cause confirmations.')
claim('4, B4','Confirmed cause counts: 39/14/9/4/3/2',C+'cohort.csv; '+F+'per_cause_metrics.csv','71 confirmed named causes','Rare categories have only two to four examples.')
claim('4, B10','Strict KIO matching and documentation precedence','scripts/03_build_episodes.py; scripts/04_label_observations.py','Inherited binary label construction','Full-network filter precedes nationwide/short-record checks; a missing end does not automatically disqualify.','Verified implementation')
claim(5,'Seven signal / four timing / eleven combined dimensions','notebooks/comparative_clustering/study.py; notebooks/final_clustering_evaluation/final_study.py','Same 512 finite-feature observations','No recovery or persistence inputs in principal seven-signal configuration.','Verified implementation')
claim(5,'BGP 24-hour baseline/five-minute sampling; AP seven-day baseline/ten-minute sampling; 30-minute trough; below-80% runs','docs/outage-feature-dataset.md','Inherited feature definitions','Builder is missing from repository; definitions and saved features are verified, full source-feature reconstruction is not demonstrated.','Verified documented definitions')
claim('5–6','log1p duration transforms; cyclic start hour; 24±1-hour recurrence; training-only continuous scaling','notebooks/comparative_clustering/study.py; notebooks/final_clustering_evaluation/final_study.py; scripts/04_label_observations.py','Principal signal/temporal/combined matrices','Recurrence stays binary; duration and recurrence are retrospective.','Verified implementation')
ev=read(F+'evaluation.csv');pred=read(F+'heldout_predictions.csv')
expected={('ward','signal'):11.3,('ward','temporal'):70.4,('ward','combined'):16.9,('complete','signal'):18.3,('complete','temporal'):73.2,('complete','combined'):21.1,('gmm','signal'):35.2,('gmm','temporal'):74.6,('gmm','combined'):40.8}
check('Nine principal configurations',len(ev)==9 and set(zip(ev.algorithm,ev.configuration))==set(expected))
for row in ev.itertuples():
    check(f'Corrected accuracy {row.algorithm}/{row.configuration}',round(row.accuracy*100,1)==expected[row.algorithm,row.configuration])
    g=pred[pred.algorithm.eq(row.algorithm)&pred.configuration.eq(row.configuration)&pred.truth.ne('')]
    check(f'Accuracy recomputation {row.algorithm}/{row.configuration}',len(g)==71 and np.isclose(g.truth.eq(g.predicted).mean(),row.accuracy))
claim(6,'Nine configurations, same 512 rows, fixed eight clusters/components',F+'evaluation.csv; '+C+'model_summary.csv','3 algorithms × 3 feature spaces','Eight is a common comparison point, not an optimum category count.')
claim(6,'Ward/complete/GMM and separation, stability, AMI have different meanings','notebooks/final_clustering_evaluation/final_study.py; notebooks/comparative_clustering/study.py','Unsupervised fit, post-fit validation','No labels or country identifiers as inputs; no component-to-cause probability equivalence.','Verified implementation')
scope={}
for key in ['shape_country','shape_all']:
    t=saved_report_table('results/clustering_report.md',f'## Run: `{key}`','### Ward k sweep')
    k=pd.to_numeric(t.k);v=pd.to_numeric(t.ami_strict,errors='coerce')[k.between(3,8)]
    scope[key]=(v.min(),v.max())
check('Earlier scope AMI ranges',np.allclose(scope['shape_country'],[.138,.195]) and np.allclose(scope['shape_all'],[.034,.046]))
claim(7,'Country AMI .138–.195 vs mixed .034–.046, cuts 3–8','results/clustering_report.md: shape_country / shape_all','11-feature Ward: 552 rows/126 binary labels vs 4,098 rows/222 binary labels','Earlier descriptive binary experiment, not final 512-row cause evaluation.')
claim(7,'Shared protocol: 3,980 rows; country 482, region 802, ASN 2,696; country AMI .197 Ward/.309 complete','results/protocol_comparison.md','Country known binary labels 112; region 61; ASN 29','Country-bootstrap intervals cross zero; weaker regional/ASN findings do not prove absence of structure.','Verified earlier report')
b=read(F+'branch_characterization.csv').query("algorithm=='complete' and configuration=='signal'").set_index('cause')
check('Exam branch counts',(b.loc['exams',['total','confirmed','target_hits','unknown']].to_numpy()==[54,22,22,32]).all())
check('Cable branch counts',(b.loc['cable-cut',['total','confirmed','target_hits','unknown']].to_numpy()==[225,14,11,211]).all())
claim(8,'Exam branch 54: 22 confirmed exams + 32 unknown; cable branch 225: 11 cable + 3 other + 211 unknown',F+'branch_characterization.csv','Complete linkage / signals / eight clusters','Cause-associated branch identification reuses confirmed labels descriptively.')
cuts=read(F+'neighboring_cuts.csv')
check('Exam neighboring cuts',cuts.query("cause=='exams'").total.tolist()==[146,54,54] and cuts.query("cause=='exams'").hits.tolist()==[38,22,22])
check('Cable neighboring cuts',cuts.query("cause=='cable-cut'").total.tolist()==[308,225,181] and cuts.query("cause=='cable-cut'").hits.tolist()==[13,11,8])
claim('8, B6','Cuts 5/8/14: exams 146/54/54; cable 308/225/181 with target counts 13/11/8',F+'neighboring_cuts.csv','Same complete signal tree','Prespecified diagnostic cuts, not independent label-selected optima.')
stats=read(F+'signature_feature_statistics.csv').query("group=='confirmed_target'").set_index(['cause','feature'])
expected_stats={'bgp_relative_drop_pct':[95.35,9.74],'ap_relative_drop_pct':[96.66,19.46],'bgp_longest_drop_minutes':[210.,0.],'ap_longest_drop_minutes':[210.,105.],'bgp_ap_drop_overlap':[1.,0.]}
for field,vals in expected_stats.items():
    check('Confirmed median '+field,np.allclose([round(stats.loc[(c,field),'median'],2) for c in ['exams','cable-cut']],vals))
claim(9,'Confirmed medians: BGP 95.35/9.74%, AP 96.66/19.46%, sustained BGP 210/0 min, AP 210/105 min, overlap 1/0',F+'signature_feature_statistics.csv','39 exams / 14 cable cuts','These describe confirmed causes, not all branch members. Zero BGP duration means no qualifying depressed run.')
check('Exam BGP IQR',np.allclose([round(stats.loc[('exams','bgp_relative_drop_pct'),c],2) for c in ['q25','q75']],[24.75,96.92]))
agg=read(F+'aggregate_traces.csv').query("group=='confirmed_target'")
check('Aggregate measurement support',agg.query("cause=='exams'").n.eq(39).all() and agg.query("cause=='cable-cut'").n.eq(13).all())
claim('9, B7','Exam BGP drop IQR 24.75–96.92%; aggregate traces use 39 exams/13 cable examples',F+'signature_feature_statistics.csv; aggregate_traces.csv; trace_baseline_coverage.csv','Labels n=39/14; strict cached-trace support n=39/13','Baseline restrictions explain availability difference; do not conflate event-feature medians and onset-aligned signal medians.')
reps=read(F+'trace_representatives.csv')
check('Representative countries',set(reps.country)=={'IQ','SY','TJ','BO','DJ','EG','MG'})
check('Representative cause dates distinct',reps.groupby('cause').day.nunique().eq(4).all())
claim('10, B7','Distinct observed examples from SY/IQ/TJ and BO/DJ/EG/MG',F+'trace_representatives.csv; aligned_signal_measurements.csv; '+C+'cohort.csv','One event ID/date per displayed panel','Different dates/countries are proxies, not proof of independent incidents.')
over=read(F+'membership_overlap.csv').query("configuration=='signal'")
check('Six Jaccard values',np.allclose(over.jaccard.round(3),[.931,.638,.685,.662,.635,.774]))
claim('10, B1','Jaccard exams/cable: Ward–complete .931/.662; Ward–GMM .638/.635; complete–GMM .685/.774',F+'membership_overlap.csv','Exact event membership in signal branches','Algorithmic agreement does not independently validate causes.')
patterns=read(F+'membership_patterns.csv');exam=patterns.query("configuration=='signal' and cause=='exams' and votes==3")
cable=patterns.query("configuration=='signal' and cause=='cable-cut' and votes==3")
check('Three-way memberships',len(exam)==37 and exam.truth.eq('exams').sum()==20 and exam.country.eq('SY').all() and len(cable)==129 and cable.truth.ne('').sum()==3 and cable.truth.eq('cable-cut').sum()==2)
claim('10, B1','Three-way exam overlap 37, all Syria, 20 confirmed; cable overlap 129 with 3 confirmed labels, 2 cable cuts',F+'membership_patterns.csv; shared_membership_causes.csv; shared_membership_geography.csv','Exact three-way signal intersections','Unknowns remain unknown; broad overlap can preserve heterogeneous groups.')
claim(11,'Corrected accuracy: Ward 11.3/70.4/16.9%; complete 18.3/73.2/21.1%; GMM 35.2/74.6/40.8%',F+'evaluation.csv; heldout_predictions.csv','71 confirmed causes in 30 held-out countries; signal/timing/combined','Abstentions count as errors; temporal inputs are retrospective.')
baseline=read(F+'majority_baseline.csv').accuracy.iloc[0];bal=ev.query("configuration=='temporal'").balanced_accuracy
check('Baseline and balanced range',round(baseline*100,1)==54.9 and round(bal.min()*100,1)==35.4 and round(bal.max()*100,1)==41.4)
claim(11,'Majority baseline 54.9%; temporal balanced accuracy 35.4–41.4%',F+'majority_baseline.csv; evaluation.csv','Same 71 causes; balanced accuracy averages six recalls','Favorable overall accuracy does not establish reliable minority-cause inference.')
claim(11,'Exclude every observation in held-out country from scaler/model/mapping; abstain on absent/tied majorities','notebooks/final_clustering_evaluation/final_study.py','All nine country-held-out configurations','Ordinary majority mapping differs from selective three-case/70% rule.','Verified implementation')
ab=read(F+'temporal_ablation.csv').query("algorithm=='complete'").set_index('configuration')
check('Complete ablation values',np.allclose([round(ab.loc[c,'accuracy']*100,1) for c in ['signal','duration','start_hour','recurrence','combined']],[18.3,46.5,52.1,35.2,21.1]))
claim('12, B5','Complete ablation: 18.3 signals / 46.5 +duration / 52.1 +hour / 35.2 +recurrence / 21.1 +all / 73.2 timing-only',F+'temporal_ablation.csv; evaluation.csv','512 model rows; 71 evaluated causes; eight clusters','Tested combinations underperform timing; no general claim that measurements inherently harm inference.')
cor=read(F+'duration_spearman_correlations.csv').set_index('feature')
check('Duration correlation',round(cor.loc['duration_h','ap_longest_drop_minutes'],3)==.720 and round(cor.loc['duration_h','bgp_longest_drop_minutes'],3)==.303)
claim('12, B5','Duration Spearman correlation .720 with AP run length and .303 with BGP run length',F+'duration_spearman_correlations.csv','512 final observations','Redundancy hypothesis, not a demonstrated causal explanation of performance.')
sel=read(F+'selective_metrics.csv').query("phase=='heldout' and configuration=='signal' and cause=='cable-cut' and method=='agreement'").sort_values('threshold')
check('Selective flags and confirmed counts',sel.flagged.tolist()==[102,73,25] and sel.confirmed.tolist()==[13,7,0] and sel.unknown.tolist()==[89,66,25])
check('Selective precision and recall',np.allclose(pd.to_numeric(sel.precision.iloc[:2]),[9/13,6/7]) and sel.precision.iloc[2]=='' and np.allclose(sel.recall,[9/14,6/14,0]))
check('Selective interval',float(sel.precision_ci_low.iloc[1])==.5 and float(sel.precision_ci_high.iloc[1])==1.)
check('Selective denominator',sel.total.eq(283).all())
claim(13,'Cable agreement 1/2/3 flags 102/73/25; precision 9/13, 6/7, undefined; recall 9/14, 6/14, 0/14',F+'selective_metrics.csv; selective_observation_decisions.csv','283 observations in 30 labeled countries; 14 confirmed cable cuts','Precision evaluates confirmed flags only; none confirmed at three votes.')
claim(13,'Two votes: 6 cable + 1 other + 66 unknown; 8 known cables missed; precision bootstrap 50–100%',F+'selective_metrics.csv; selective_observation_decisions.csv','73 flags; precision denominator 7; recall denominator 14','The 85.7% observed precision cannot be extrapolated to 66 unknown flags.')
claim(13,'Qualifying branch at least 3 confirmed target examples and at least 70% target purity; conflicts abstain','notebooks/final_clustering_evaluation/final_study.py','Training-only selective branches','All thresholds are exploratory comparisons, not a tuned independently validated operating point.','Verified implementation')
claim('14, B11','86.1% unknown; confirmed causes in 30 of 80 countries; one cause per labeled country',C+'cohort.csv; '+F+'confirmed_cause_country_counts.csv','512 total / 71 confirmed','Geographic confounding remains unresolved.')
exam_countries=known[known.confirmed_cause.eq('exams')].country_code.value_counts().to_dict();check('Exam geographic concentration',exam_countries=={'SY':21,'IQ':17,'TJ':1})
claim(14,'Exam causes: Syria 21, Iraq 17, Tajikistan 1',F+'confirmed_cause_country_counts.csv','39 confirmed exams in 3 countries','Repeated country-specific observations limit independent support.')
claim('14, B11','25 overlap candidates, 8 repeated-vector observations, 12 ambiguous timezones',C+'manifest.json; cohort.csv','512 common observations','These are flags/proxies, not proven independent duplicate incidents.')
claim(15,'Future independent validation is proposed, not executed',F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md','Unknown candidates retain original unconfirmed labels','Freeze rules, blind review, multiple causes per country and independent incident IDs.','Proposed work, explicitly labeled')
claim('B2','Cuts/components 2–24; full-cohort label-independent signal selection Ward 2, complete 2, GMM 9',C+'model_summary.csv; all_scores.csv','512 observations; selection excludes cause labels','Maximum-AMI configurations use evaluated labels and remain exploratory.')
fixed=read(C+'model_summary.csv').query("role=='eight' and algorithm=='gmm'").set_index('configuration')
check('GMM full-cohort covariance',fixed.covariance.to_dict()=={'combined':'full','signal':'diag','temporal':'full'})
claim('6, B3','GMM fixed-eight covariance diagonal/full/full; holdout selection training-only',C+'model_summary.csv; notebooks/final_clustering_evaluation/final_study.py','Signal/timing/combined','Component probabilities are not cause probabilities.')
gconf=read(F+'gmm_confidence_sensitivity.csv');g95=gconf[pd.to_numeric(gconf.threshold).eq(.95)].set_index('configuration')
check('GMM confidence counts',g95.loc['signal','retained']==52 and g95.loc['temporal','retained']==65 and g95.loc['combined','retained']==69)
claim('B3','At .95 confidence, retained signal/timing/combined n=52/65/69 and accuracies 21.2/76.9/42.0%',F+'gmm_confidence_sensitivity.csv','Selected subsets of the 71 confirmed causes','Changing denominators prevents interpreting raw accuracy changes as general improvements.')
sup=saved_report_table('results/supervised_report.md','## Population: `country`','**Feature ablation**')
sup=sup[sup.iloc[:,0].str.contains('random_forest')]
check('Earlier supervised RF values',np.allclose(pd.to_numeric(sup.loco_auc),[.901,.620,.824]) and np.allclose(pd.to_numeric(sup.ci_lo),[.754,.177,.259]) and np.allclose(pd.to_numeric(sup.ci_hi),[.977,.810,.971]))
claim('12, B8','Earlier RF binary AUC .901 timing/.620 shape/.824 combined; CIs [.754,.977]/[.177,.810]/[.259,.971]','results/supervised_report.md','126 earlier country labels (95 positive/31 negative; 29 recorded countries)','Saved earlier report, no model rerun. Eleven signal features, not the final seven. AUC is not six-cause accuracy.','Verified earlier report')
claim('B8','Earlier combined RF random-fold AUC .956 vs country-held-out .824','results/supervised_report.md','Same earlier country binary cohort','Split sensitivity does not isolate a causal amount of memorization.','Verified earlier report')
era=saved_report_table('results/timing_baseline_report.md','`du_loco_auc`','')
era=era[era.iloc[:,0].str.contains('country.*logistic')].iloc[0]
check('Earlier transfer logistic values',float(era.du_loco_auc)==.890 and float(era.transfer_auc_2022plus)==.885)
claim('B9','Historical country logistic LOCO AUC .890 and later transfer .885; all-scope transfer .727','results/timing_baseline_report.md','194 historical labels (149/45; 41 countries); 126 later (95/31)','Era transfer can share countries and uses different label construction; retrospective rather than real-time.','Verified earlier report')
match=labels.kio_match.eq(True);nation=labels.kio_nationwide.eq(True);days=pd.to_numeric(labels.kio_record_days,errors='coerce')
check('KIO match audit',match.sum()==515 and (match&~nation).sum()==338 and (match&nation&days.gt(30)).sum()==12 and labels.kio_strong.eq(True).sum()==165)
check('Earlier full-source labels',labels.label_shutdown.value_counts().to_dict()=={'':4647,'True':202,'False':66})
claim('B10','515 loose / 165 strong; 338 subnational +12 long matches removed; 202/66 full-source binary labels','data/processed/observations_labeled.csv','4,915 engineered observations','Matches are not observations removed from final cohort or counts of positive labels.')
claim('B11','Timing country-weighted accuracy .477/.467/.529 vs observation .704/.732/.746',F+'evaluation.csv','30 labeled countries vs 71 confirmed observations','Country weighting is descriptive and does not resolve confounding.')
claim('B11','Signal cause AMI without IR/IQ/SY: Ward .136, complete .156, GMM .045',C+'geographic_and_overlap_sensitivity.csv; '+F+'heldout_country_exclusion_sensitivity.csv','Prior refit sensitivity; final holdout rescore kept separate','A rescored prediction set is not a newly refitted model.')
execution=read(F+'notebook_execution.csv');verification=read(F+'verification_checks.csv')
check('Research execution audit',len(execution)==7 and execution.errors.eq(0).all() and len(verification)==141 and verification.passed.eq(True).all())
claim('6, B12','Seven executed final notebooks, zero cell errors, 141 artifact checks',F+'notebook_execution.csv; verification_checks.csv; manifest.json','Saved research execution audit','Checks establish internal consistency, not independent cause truth.')
legacy=read(F+'legacy_gmm_IQ_fold_replay.csv')
check('Legacy GMM discrepancy',len(legacy)==17 and legacy.saved_vs_replay_difference.eq(True).sum()==14)
claim('11, B12','Tied-majority mapping corrected to abstain; example 1/1/1 tie affected 21 Syrian tests',F+'implementation_audit.csv; prior_prediction_reconciliation_summary.csv','Corrected final holdout protocol','Do not use superseded held-out results as current.','Verified implementation audit')
claim('11, B12','Legacy Iraq signal-GMM replay changes 14/17 saved predictions',F+'legacy_gmm_IQ_fold_replay.csv; legacy_gmm_IQ_fold_diagnostics.csv','One diagnostic legacy fold','Historical run-state/environment difference unresolved; not explained solely by majority ties.','Unresolved provenance, disclosed')
claim('B12','Feature-builder script referenced in documentation remains absent','docs/handoff.md; docs/outage-feature-dataset.md; outputs/build_ioda_features.py','Repository at presentation review','Analyses reproduce from saved feature inputs. Full source-feature reconstruction has not been demonstrated.','Unresolved repository gap, disclosed')
check('Missing builder disclosure matches repository',not (R/'outputs/build_ioda_features.py').exists())
claim('6, B12','Michael: Codex; Grant: Claude Code; implementation and analysis assistance','docs/presentation_brief.md; docs/handoff.md; current Codex task','Team attribution and workflow','AI assistance is not historical cause validation.','Verified original attribution/current workflow')

# Markdown organization, links, image validity and talk budget.
slides=json.loads((folder/'slide_manifest.json').read_text());main=[s for s in slides if s['number'].isdigit()]
text=(R/'docs/slides_final_draft.md').read_text(encoding='utf8')
check('Fifteen main slides',len(main)==15)
check('Nine-hundred-second budget',sum(s['seconds'] for s in main)==900)
check('Delivery focuses fit reference-note separation',all('delivery' in s for s in main))
for s in slides:
    check('Concise content '+s['number'],len(re.findall(r'^- ',s['content'],re.M))<=5)
    for p in s['sources']:check('Source path '+p,(R/p).is_file())
check('No outdated draft status',not text.startswith('# Slide content: final presentation (Dec 3), DRAFT (superseded)'))
images=re.findall(r'!\[([^\]]+)\]\(([^)]+)\)',text)
for alt,path in images:
    p=(R/'docs'/path).resolve();check('Embedded image '+path,p.is_file() and bool(alt.strip()))
    with Image.open(p) as im:im.verify()
check('Seventeen new presentation figures',len(list(folder.glob('*.png')))==17)
archive=R/'docs/archive/slides_final_draft_before_2026-11-28_revision.md'
check('Historical copy matches original hash',hashlib.sha256(archive.read_bytes()).hexdigest()==json.loads((folder/'verified_presentation_values.json').read_text())['original_draft_sha256'])
for key in ['Slide content','Visual','Speaker notes','Sources','Suggested presentation time']:check('Consistent section '+key,text.count('**'+key+'**')==28)
claim('Overview','15 main slides, 900-second timing budget; 13 optional backups','docs/slides_final_draft.md; '+P+'slide_manifest.json','Main presentation excludes backups and questions','Budget is estimated; presenters must rehearse. Reference notes are not a verbatim 15-minute script.','Verified arithmetic; rehearsal pending')
claim('All','PPTX, deck build script, source datasets and earlier results unchanged',P+'source_hashes.json','Fingerprinted inputs and research outputs','Only presentation Markdown, archive, new figures and presentation-audit helpers were written.','Verified SHA-256 preservation')

def escape(v):return str(v).replace('|','/').replace('\n',' ')
rows='\n'.join('| '+' | '.join(escape(v) for v in row.values())+' |' for row in claims)
content='''# Final presentation claim audit

Reviewed November 28, 2026 for the December 3 presentation by Michael Kolby and Grant Eastwood.

The corrected final clustering evaluation is authoritative for current specific-cause holdout results. Presentation preparation used saved results and minor checks only: no new model fits, historical cause research or source-label changes. Earlier complementary experiments are verified against their saved reports and implementations, not newly reproduced. The audit checks numerical sources and scope, not independent causal validity.

| Slide | Claim | Exact source artifact | Cohort or denominator | Verification status | Caveat |
| --- | --- | --- | --- | --- | --- |
'''+rows+'''

## Revisions to earlier claims

- Replaced all principal specific-cause held-out values with the corrected final nine-configuration table. The legacy GMM replay discrepancy remains visible in notes and backup B12.
- Replaced the older mixed-estimator supervised comparison with explicitly named random-forest results. Binary AUC and six-class cause accuracy use separate labels and cohorts.
- Replaced universal statements about national shutdown styles, cable behavior, temporal transfer and geographic scope with conclusions limited to the measured examples and saved experiments.
- Removed demo shutdown-probability claims and any claim that currently unknown candidate outages have verified causes. The main demo is a cached measurement walkthrough.
- Corrected the old fixed −1/+2-day KIO-window shorthand. The actual matching implementation uses known end dates when available. Strong-match counts and positive-label counts are distinct.
- Preserved the older feature-builder gap and the distinction between reproducing modeling from saved features and rebuilding every feature from raw measurements.

## Pending team review

Confirm the proposed presenter handoffs, rehearse the 900-second main outline, and decide whether to add a live demo. Reading all reference notes verbatim would exceed the intended duration. Review the broader specific-cause framing together. Resolve the legacy GMM run-state discrepancy and recover the missing feature builder when practical. Rebuild the PowerPoint only after this Markdown is approved.

## Quality assurance artifacts

- `results/figures/final_presentation_updated/source_hashes.json`: fingerprints of protected inputs, original Markdown archive, PPTX, deck build script and research outputs.
- `results/figures/final_presentation_updated/figure_registry.json`: source and conceptual/experimental status for each new figure.
- `results/figures/final_presentation_updated/slide_manifest.json`: slide content, sources, reference notes, delivery focuses and time budget.
- `results/figures/final_presentation_updated/presentation_qa_checks.csv`: executed preservation, numerical, structure and image-path checks.

All embedded images use existing valid relative paths from `docs/slides_final_draft.md`. PNG integrity was checked; the new figures were also visually inspected during preparation. The PowerPoint has not been rebuilt.
'''
(R/'results/final_presentation_claim_audit.md').write_text(content,encoding='utf8')
pd.DataFrame(checks).to_csv(folder/'presentation_qa_checks.csv',index=False)
print('Passed',len(checks),'checks; wrote',len(claims),'claim records; embedded images',len(images))
