"""Verify presentation claims against saved artifacts, with no model fitting."""
from pathlib import Path
from io import StringIO
import sys,json,re,hashlib
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from PIL import Image
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from deck_source import read_slides

R=Path(sys.argv[1]).resolve();F='results/final_clustering_evaluation/';C='results/comparative_clustering/'
P='results/figures/final_presentation_updated/';folder=R/P
checks=[];claims=[];legacy_slides=True
def check(name,condition):
    assert bool(condition),name
    checks.append(dict(check=name,status='PASS'))
def read(path):return pd.read_csv(R/path,keep_default_na=False)
def claim(slide,text,source,cohort,caveat='',status='Verified saved outputs'):
    slide=str(slide)
    mapping={'7':'B14','8':'7','9':'8','10':'10' if any(v in text.lower() for v in ['jaccard','three-way']) else '9'}
    if legacy_slides:slide=', '.join(mapping.get(v.strip(),v.strip()) for v in slide.split(','))
    claims.append(dict(slide=slide,claim=text,source=source,cohort=cohort,status=status,caveat=caveat))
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
archives={'results/final_presentation.pptx':'results/archive/final_presentation_before_rebuild_2026-11-28.pptx',
          'scripts/12_build_deck.py':'scripts/archive/12_build_deck_before_rebuild_2026-11-28.py'}
for path,h in hashes.items():
    candidate=R/archives.get(path,path)
    check(('Preserved historical presentation: ' if path in archives else 'Unchanged source: ')+path,
          hashlib.sha256(candidate.read_bytes()).hexdigest()==h)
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


# Current Markdown, native PowerPoint, rendered outputs and final revision checks.
legacy_slides=False
revision=folder/'clarity_2026_11_29'
slides=read_slides(R/'docs/slides_final_draft.md');main=[s for s in slides if s['number'].isdigit()]
text=(R/'docs/slides_final_draft.md').read_text(encoding='utf8')
check('Fifteen main and seventeen backup slides',len(main)==15 and len(slides)==32)
check('830-second main budget and 70-second buffer',sum(s['seconds'] for s in main)==830 and 900-830==70)
roles=pd.DataFrame(main).groupby('presenter').seconds.sum().to_dict()
check('Balanced proposed speaker allocation',roles=={'Both':35,'Grant':370,'Michael':425})
for s in slides:
    check('Concise content '+s['number'],len(re.findall(r'^- ',s['content'],re.M))<=5)
    for source_path in s['sources']:check('Source path '+source_path,(R/source_path).is_file())
for key in ['Slide content','Visual','Speaker notes','Sources','Suggested presentation time']:
    check('Consistent section '+key,text.count('**'+key+'**')==32)
for alt,path in re.findall(r'!\[([^\]]+)\]\(([^)]+)\)',text):
    image=(R/'docs'/path).resolve();check('Embedded image '+path,image.is_file() and bool(alt.strip()))
    with Image.open(image) as im:im.verify()
check('Dedicated consistency slide',main[9]['title']=='Agreement across clustering methods')
check('Earlier scope moved to backup',next(s for s in slides if s['number']=='B14')['title']=='Earlier Geographic Scope Comparison')
check('Retrospective signal limitations disclosed','including signal-only' in text and 'event-window' in text)
for a,values in [('ward',[.329,.596,.384]),('complete',[.353,.566,.444]),('gmm',[.282,.752,.325])]:
    row=ev[ev.algorithm.eq(a)&ev.configuration.eq('signal')].iloc[0]
    check('Signal-only fixed-eight tradeoffs '+a,np.allclose(row[['silhouette','stability','cause_ami']].to_numpy(float).round(3),values))
claim('10, B2','Signal-only silhouette / stability / cause AMI: Ward .329/.596/.384; complete .353/.566/.444; GMM .282/.752/.325',F+'evaluation.csv; '+C+'model_summary.csv','512 observations; 71 confirmed causes','Complete is an exploratory descriptive illustration; GMM has highest subsampling stability. No universal optimum.')
for a,values in [('ward',[70.4,35.4,47.7]),('complete',[73.2,41.4,46.7]),('gmm',[74.6,37.5,52.9])]:
    row=ev[ev.algorithm.eq(a)&ev.configuration.eq('temporal')].iloc[0]
    check('Temporal weighting comparison '+a,np.allclose((row[['accuracy','balanced_accuracy','country_weighted_accuracy']].to_numpy(float)*100).round(1),values))
claim(11,'Timing overall / balanced / country weighted: Ward 70.4/35.4/47.7%; complete 73.2/41.4/46.7%; GMM 74.6/37.5/52.9%',F+'evaluation.csv; heldout_predictions.csv','71 confirmed observations; six cause classes; 30 labeled countries','Weights observations, causes and countries differently; no reliable general-purpose attribution claim.')
iq=d[d.event_id.eq('612072a4abaf-r3763')].iloc[0]
check('Actual Iraq walkthrough features',np.allclose(iq[['bgp_relative_drop_pct','ap_relative_drop_pct','bgp_longest_drop_minutes','ap_longest_drop_minutes','bgp_ap_drop_overlap','duration_h']].to_numpy(float),[34.611399,66.497031,210,240,.916667,4.333333],atol=1e-6))
claim(9,'Iraq 2023-06-01: BGP/AP typical drops 34.6/66.5%; runs 210/240 min; overlap .917; documented duration 4h20m',C+'cohort.csv; '+F+'aligned_signal_measurements.csv','Existing confirmed event 612072a4abaf-r3763','Features summarize event behavior; plausible mechanisms are not established by traces.')
baseline_counts=read(F+'trace_baseline_coverage.csv')
check('Baseline passing counts differ from per-bin availability',baseline_counts.groupby('signal').usable.sum().eq(508).all())
claim('8, B7','508/512 pass each baseline rule; confirmed aggregate per-bin counts are 39 exams and 13 cables throughout saved grid',F+'trace_baseline_coverage.csv; aggregate_traces.csv','Baseline passes and actual per-bin contributors have distinct denominators','Constant per-bin support is verified for these confirmed aggregates only, not every trace/group.')
claim('6, 11–14','Both signal-only and timing configurations are retrospective','docs/outage-feature-dataset.md; notebooks/final_clustering_evaluation/final_study.py','Event-window medians, sustained losses, overlap; duration and recurrence add hindsight','The final fixed-eight/rule choices followed exploratory development, not independent preregistration.','Verified implementation/context')

historical=json.loads((revision/'historical_copies.json').read_text())
for item in historical:
    with ZipFile(R/item['archive']) as archived:
        check('Pre-polish historical copy '+item['member'],hashlib.sha256(archived.read(item['member'])).hexdigest()==item['sha256'])
for source_path,h in json.loads((revision/'research_source_hashes.json').read_text()).items():
    check('Current research input unchanged '+source_path,hashlib.sha256((R/source_path).read_bytes()).hexdigest()==h)
manifest=json.loads((revision/'powerpoint_manifest.json').read_text())
check('Canonical Markdown and PowerPoint manifest hash',hashlib.sha256((R/'docs/slides_final_draft.md').read_bytes()).hexdigest()==manifest['source_sha256'])
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
with ZipFile(R/'results/final_presentation.pptx') as package:
    check('PowerPoint ZIP integrity',package.testzip() is None)
    presentation=ET.fromstring(package.read('ppt/presentation.xml'))
    size=presentation.find('p:sldSz',ns).attrib
    check('Native widescreen 16:9',int(size['cx'])*9==int(size['cy'])*16)
    ppt_slides=[p for p in package.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',p)]
    check('Saved PowerPoint contains all 32 slides',len(ppt_slides)==32)
    for i,s in enumerate(slides,1):
        root=ET.fromstring(package.read(f'ppt/slides/slide{i}.xml'))
        visible=' '.join(t.text or '' for t in root.findall('.//a:t',ns))
        check('Native title '+s['number'],' '.join(s['title'].split()) in ' '.join(visible.split()))
        check('Editable native text '+s['number'],len(root.findall('.//p:sp',ns))>=3)
        note=ET.fromstring(package.read(f'ppt/notesSlides/notesSlide{i}.xml'))
        notes=' '.join(t.text or '' for t in note.findall('.//a:t',ns))
        check('Embedded source and speaker notes '+s['number'],manifest['source_sha256'] in notes and all(v in notes for v in s['sources']))
        if s['delivery']:check('Embedded delivery focus '+s['number'],s['delivery'] in notes)
    for i in [10,11,17,32]:
        root=ET.fromstring(package.read(f'ppt/slides/slide{i}.xml'))
        check('Editable evidence table slide '+str(i),bool(root.findall('.//a:tbl',ns)))
render_dir=R/'results/figures/deck_preview_final'
renders=sorted(render_dir.glob('*.PNG'))
check('All saved slides rendered by PowerPoint',len(renders)==32)
for image in renders:
    with Image.open(image) as im:check('Widescreen native render '+image.name,im.size==(1600,900))
review=json.loads((revision/'visual_review.json').read_text(encoding='utf8'))
check('Human-scale visual inspection covers every saved slide',len(review['slides'])==32 and all(v['status']=='reviewed' for v in review['slides']))
for item in review['slides']:
    check('Reviewed render unchanged '+item['file'],hashlib.sha256((render_dir/item['file']).read_bytes()).hexdigest()==item['sha256'])
check('PDF review copy exists',(R/'results/final_presentation_review.pdf').is_file())
pdf_bytes=(R/'results/final_presentation_review.pdf').read_bytes()
check('Native PDF contains 32 page objects',len(re.findall(rb'/Type\s*/Page\b',pdf_bytes))==32 and pdf_bytes.startswith(b'%PDF'))
layout=json.loads((revision/'native_layout_checks.json').read_text(encoding='utf-8-sig'))
check('Native layout measurements present',len(layout)>200)
bad=[v for v in layout if v.get('overflow')]
check('No native text-frame overflow warnings',not bad)
claim('Overview','15 main slides / 17 backups; estimated main 830 seconds (13:50), buffer 70 seconds','docs/slides_final_draft.md; '+P+'clarity_2026_11_29/powerpoint_manifest.json','Michael 425s / Grant 370s / both 35s','Estimated allocation; not an observed rehearsal.','Verified timing arithmetic')
claim('All','Editable PowerPoint rebuilt from Markdown; native rendering and PDF review copy generated','scripts/12_build_deck.py; scripts/presentation/build_powerpoint.ps1','32 saved slides; embedded notes; 1600×900 native renders','Actual PowerPoint rendering, not approximate image reconstruction.','Verified package/render outputs')
claim('All','Scientific inputs preserved; preceding Markdown, PPTX, PDF, scripts, figures and QA records archived',P+'clarity_2026_11_29/historical_copies.json; research_source_hashes.json','Presentation revisions only; no research reruns or label changes','Preceding version preserved in the November 29 ZIP snapshot.','Verified SHA-256 preservation')

# Targeted November 29 polish checks reuse the unchanged scientific verification above.
by_number={s['number']:s for s in slides}
example=json.loads((revision/'conceptual_overlap_example.json').read_text())
joint=np.array(example['joint_observed'],bool);bgp=np.array(example['bgp_depressed'],bool);ap=np.array(example['ap_depressed'],bool)
intersection=int((joint&bgp&ap).sum());union=int((joint&(bgp|ap)).sum())
check('Conceptual overlap recomputed from jointly observed bins',joint.all() and (intersection,union)==(5,12) and np.isclose(example['overlap'],5/12) and example['displayed_overlap']=='0.417')
check('Conceptual depressed runs differ',example['bgp_run_minutes']==80 and example['ap_run_minutes']==90 and bgp.sum()==8 and ap.sum()==9)
check('Conceptual image SHA256',hashlib.sha256((revision/example['image']).read_bytes()).hexdigest()==example['sha256'])
source_years=raw['Begin time'].astype(str).str.extract(r'(20\d{2})',expand=False).dropna().astype(int)
engineered_years=pd.to_datetime(source.start_utc,utc=True,errors='coerce').dt.year
check('Documentation years and engineered cohort years',(source_years.min(),source_years.max(),engineered_years.min(),engineered_years.max())==(2018,2024,2022,2024))
claim(5,'Conceptual BGP 80-min / AP 90-min runs; 5 jointly depressed bins / 12 either-depressed bins = .417',P+'clarity_2026_11_29/conceptual_overlap_example.json; scripts/presentation/polish_assets.py','Twelve jointly observed ten-minute teaching bins; not measured outage data','Intersection [30,80) and union [0,120); no recovery or persistence inputs added.','Verified conceptual arithmetic')
for cc,year in [('SY',2022),('IQ',2023),('TJ',2024)]:
    row=reps[reps.country.eq(cc)].iloc[0]
    check('Preserved geographic walkthrough '+cc,int(str(row.day)[:4])==year)
check('Dataset construction workflow visible in canonical source',all(v in by_number['3']['content'].lower() for v in ['2018–2024','resolve entities','deduplicate','retrieve bgp','engineer features','check quality','2022+']))
check('Retrospective conclusion and preliminary application',all(v in by_number['15']['content'] for v in ['preliminary potential','remains unvalidated','retrospective']))
check('Selective threshold references point to B17','backup B17' in by_number['13']['visual'] and 'backup B17' in by_number['13']['notes'] and not re.search(r'\bB1\b',by_number['13']['visual']+by_number['13']['notes']))
check('Every backup reference exists',set(re.findall(r'\bB\d+\b',text)).issubset(by_number))
check('All principal delivery focuses present',all(s['delivery'] for s in main))
claim(3,'Historical documentation 2018–2024; engineered measurement records from 2022 onward; finite-input filtering yields the common cohort','data/raw/investigated_ioda/Investigated IODA outages - Combined.csv; docs/outage-feature-dataset.md; '+C+'manifest.json','7,183 source observations / 4,915 engineered records / 512 common country inputs','Describes the dataset and workflow, not a claim that all earlier IODA measurements are unavailable.','Verified source data/documentation')
claim(13,'Signal-only cable-cut suggestions require at least two of Ward/complete/GMM; branch rule remains ≥3 target cases and ≥70% purity',F+'selective_metrics.csv; notebooks/final_clustering_evaluation/final_study.py','73 held-out flags: 6 cable / 1 other confirmed / 66 unknown','Algorithm agreement is distinct from branch qualification; two votes is not independently optimized.')
claim('14–15','Repeated observations, unavailable incident IDs, retrospective features and unverified candidate causes limit attribution',C+'cohort.csv; '+F+'FINAL_CLUSTERING_EVALUATION_SUMMARY.md','512 observations are not necessarily independent physical incidents','Reliable general-purpose attribution remains unvalidated.','Verified limitations/context')
with ZipFile(R/'results/final_presentation.pptx') as package:
    visible={i:' '.join(t.text or '' for t in ET.fromstring(package.read(f'ppt/slides/slide{i}.xml')).findall('.//a:t',ns)) for i in [3,6,8,13,14,15]}
    for i,terms in {3:['2018–2024','Retrieve BGP','2022+','7,183','4,915','632','512','71'],6:['9 comparisons','eight exploratory clusters/components'],
            8:['Examination shutdowns','Cable cuts','Typical probing loss exceeds BGP loss'],
            13:['at least two of three','85.7%','42.9%','at least 3','70%','66 unknown'],
            14:['441 of 512','30/80','incident identifiers','Retrospective signal/timing'],
            15:['preliminary potential','remains unvalidated']}.items():
        check('Targeted wording rendered as editable text '+str(i),all(v in visible[i] for v in terms))
with ZipFile(R/'results/archive/presentation_before_clarity_2026-11-29.zip') as archived:
    check('Pre-polish ZIP integrity',archived.testzip() is None)
    with TemporaryDirectory() as temp:
        old=Path(temp)/'previous.md';old.write_bytes(archived.read('docs/slides_final_draft.md'))
        previous=read_slides(old)
    keys=['title','content','visual','notes','delivery','sources','seconds','presenter']
    for before,after in zip(previous,slides):
        check('Preserved slide ordering/role/time '+after['number'],all(before[k]==after[k] for k in ['number','seconds','presenter']))
        check('Preserved full research notes '+after['number'],all(before[k]==after[k] for k in ['notes','delivery','sources']))
        if after['number'].startswith('B'):
            check('Unchanged slide content/notes '+after['number'],all(before[k]==after[k] for k in keys))
    for item in historical:
        if item['source'].startswith(('results/figures/final_presentation_updated/rebuild_2026_11_28/','results/figures/final_presentation_updated/polish_2026_11_29/')):
            check('Preceding presentation evidence unchanged '+item['source'],hashlib.sha256((R/item['source']).read_bytes()).hexdigest()==item['sha256'])
bars=[v for v in layout if v['kind']=='data_bar']
check('Editable selective composition counts',len(bars)==3 and [v['count'] for v in bars]==[6,1,66])
check('Editable selective composition drawn to scale',np.allclose([v['width'] for v in bars],np.array([6,1,66])*874/73))
weighting=by_number['11']['tables'][0]
for j,algorithm in enumerate(['ward','complete','gmm'],1):
    row=ev[ev.algorithm.eq(algorithm)&ev.configuration.eq('temporal')].iloc[0]
    check('Transposed weighting table '+algorithm,[weighting[i][j] for i in [1,2,3]]==[f'{row[k]*100:.1f}%' for k in ['accuracy','balanced_accuracy','country_weighted_accuracy']])
check('Native dataset funnel matches original counts',[r[0] for r in by_number['3']['tables'][0][1:]]==['7,183','4,915','632','512','71'])

def escape(value):return str(value).replace('|','/').replace('\n',' ')
rows='\n'.join('| '+' | '.join(escape(v) for v in row.values())+' |' for row in claims)
content='''# Final presentation claim audit

Revised for formatting and communication clarity on November 29, 2026 for Michael Kolby and Grant Eastwood's December 3 presentation.

The corrected final evaluation is authoritative for current specific-cause holdout results. This task uses saved outputs and minor calculations, with no new model fits, retrieval or historical cause investigations. Earlier binary/scope/transfer results retain their distinct cohorts and metrics. Source checks support internal consistency, not independent causal truth.

| Final slide | Claim | Supporting source artifact | Cohort or denominator | Verification status | Relevant caveat |
| --- | --- | --- | --- | --- | --- |
'''+rows+'''

## Current presentation and preservation

`docs/slides_final_draft.md` is the canonical content source read by `scripts/12_build_deck.py`. The builder calls native PowerPoint automation, embeds editable text/tables and speaker notes, saves `results/final_presentation.pptx`, then reopens that saved file to export actual PNG renders and `results/final_presentation_review.pdf`. Original PowerPoint, script, reviewed Markdown and claim audit are preserved in the archive paths recorded in `historical_copies.json`.

The legacy presentation `source_hashes.json` describes the earlier revision. For the intentionally replaced PPTX/builder, this audit validates its expected hashes against their historical copies. Scientific source hashes remain unchanged. The current source/asset hashes and repository state are recorded in `powerpoint_manifest.json`; local research/presentation additions are not claimed to be in the base commit.

## Methodological disclosures retained

- All principal configurations are retrospective, including signal-only event-window features.
- Fixed-eight and branch rules followed exploratory development, not an independent preregistered external test.
- Predominantly unlabeled groups remain candidate cause associations. Jaccard consistency is not independent historical validation.
- Precision among confirmed selective flags does not establish precision on unknowns. Three-vote precision is undefined where no flags have confirmed causes.
- Cause-mapping ties now abstain. The legacy GMM 14/17 replay discrepancy remains unresolved.
- The upstream original feature builder remains absent. Reproducibility from saved feature inputs does not establish complete end-to-end feature reconstruction.

## Team review

Rehearse the estimated 13:50 main outline, confirm presenter handoffs, and use only selected reference detail during delivery. The proposal allocates Michael 425 seconds, Grant 370 seconds and 35 seconds jointly. Cached measurements support the data walkthrough without Internet access. Independent historical validation and general-purpose cause attribution remain future work.

## QA records

Current evidence is under `results/figures/final_presentation_updated/clarity_2026_11_29/`: `historical_copies.json`, `research_source_hashes.json`, `figure_registry.json`, `conceptual_overlap_example.json`, `powerpoint_manifest.json`, `native_layout_checks.json`, and `presentation_qa_checks.csv`. Actual renders are in `results/figures/deck_preview_final/`. Visual inspection is recorded separately in `visual_review.json` after viewing the saved-deck images. The complete preceding Markdown, PPTX, PDF, scripts, figures, renders and QA records are preserved in `results/archive/presentation_before_clarity_2026-11-29.zip`. November 28 scientific inputs and assets remain unchanged.
'''
(R/'results/final_presentation_claim_audit.md').write_text(content,encoding='utf8')
pd.DataFrame(checks).to_csv(revision/'presentation_qa_checks.csv',index=False)
print('Passed',len(checks),'checks;',len(claims),'claim records; canonical deck/notes/PDF verified.')
