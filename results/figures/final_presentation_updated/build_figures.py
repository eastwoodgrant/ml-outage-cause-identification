"""Presentation figures from saved results only. No fitting, retrieval or source-label edits.
Run from any directory: python build_figures.py REPOSITORY
"""
from pathlib import Path
import sys,re,json,hashlib,shutil
from io import StringIO
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from scipy.cluster.hierarchy import dendrogram,to_tree,cut_tree
import joblib

ROOT=Path(sys.argv[1]).resolve()
OUT=ROOT/'results/figures/final_presentation_updated'
OUT.mkdir(parents=True,exist_ok=True)
FINAL=ROOT/'results/final_clustering_evaluation'
COMP=ROOT/'results/comparative_clustering'
BLUE='#2A78D6';ORANGE='#EB6834';PURPLE='#7963AD';GRAY='#B8BBC0';INK='#181818'
plt.rcParams.update({'font.family':'Arial','font.size':14,'axes.titlesize':17,
    'axes.labelsize':14,'xtick.labelsize':12,'ytick.labelsize':12,
    'axes.spines.top':False,'axes.spines.right':False,'text.color':INK,
    'axes.labelcolor':INK,'figure.facecolor':'white','savefig.facecolor':'white'})
registry=[]
def read(path):return pd.read_csv(ROOT/path,keep_default_na=False)
def save(fig,name,source,kind='Experimental data'):
    fig.savefig(OUT/name,dpi=180,bbox_inches='tight');plt.close(fig)
    registry.append(dict(file=name,source=source,kind=kind))
def table(text):
    result=pd.read_csv(StringIO(text),sep='|').dropna(axis=1,how='all').map(lambda x:x.strip() if isinstance(x,str) else x)
    result.columns=result.columns.str.strip()
    return result
def section_table(path,heading,anchor):
    text=(ROOT/path).read_text(encoding='utf8').split(heading,1)[1]
    if anchor:text=text.split(anchor,1)[1]
    lines=text.splitlines();start=next(i for i,l in enumerate(lines) if l.startswith('|'))
    lines=lines[start:];stop=next((i for i,l in enumerate(lines) if not l.startswith('|')),len(lines))
    selected=[lines[0]]+lines[2:stop]
    return table('\n'.join(selected))

# Preserve the old Markdown exactly once and fingerprint all source artifacts used here.
draft=ROOT/'docs/slides_final_draft.md'
archive=ROOT/'docs/archive/slides_final_draft_before_2026-11-28_revision.md'
archive.parent.mkdir(exist_ok=True)
if not archive.exists():shutil.copy2(draft,archive)
paths=[ROOT/'results/final_presentation.pptx',ROOT/'scripts/12_build_deck.py',archive,
    ROOT/'data/processed/IODA-outage-features.csv',ROOT/'data/processed/observations_labeled.csv',
    ROOT/'data/raw/investigated_ioda/Investigated IODA outages - Combined.csv',
    ROOT/'results/clustering_report.md',ROOT/'results/supervised_report.md',
    ROOT/'results/protocol_comparison.md',ROOT/'results/timing_baseline_report.md']
paths+=list(FINAL.glob('*.csv'))+list(COMP.glob('*.csv'))
paths+=[FINAL/'manifest.json',ROOT/'notebooks/final_clustering_evaluation/final_study.py',
    ROOT/'notebooks/comparative_clustering/study.py',COMP/'models/complete_signal_tree.joblib']
hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
manifest_file=OUT/'source_hashes.json'
if manifest_file.exists():
    for path,h in json.loads(manifest_file.read_text()).items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h,'Changed protected input: '+path
else:manifest_file.write_text(json.dumps(hashes,indent=2),encoding='utf8')

cohort=read('results/comparative_clustering/cohort.csv')
features=read('data/processed/IODA-outage-features.csv');labels=read('data/processed/observations_labeled.csv')
raw=read('data/raw/investigated_ioda/Investigated IODA outages - Combined.csv')
ev=read('results/final_clustering_evaluation/evaluation.csv')
pred=read('results/final_clustering_evaluation/heldout_predictions.csv')
causes=cohort.loc[cohort.confirmed_cause.ne(''),'confirmed_cause'].value_counts()
assert [len(raw),len(features),int(features.scope.eq('country').sum()),len(cohort),int(causes.sum())]==[7183,4915,632,512,71]
assert causes.to_dict()=={'exams':39,'cable-cut':14,'generic-technical':9,'government-ordered':4,'maintenance':3,'power-outage':2}
assert cohort.country_code.nunique()==80 and cohort.loc[cohort.confirmed_cause.ne(''),'country_code'].nunique()==30
assert pd.to_numeric(cohort.shutdown,errors='coerce').value_counts().to_dict()=={1.:92,0.:31}
for row in ev.itertuples():
    k=pred[(pred.algorithm==row.algorithm)&(pred.configuration==row.configuration)&pred.truth.ne('')]
    assert len(k)==71 and np.isclose(k.truth.eq(k.predicted).mean(),row.accuracy)

# 1. Different-size funnels need labels large enough to reveal the small final stages.
fig,ax=plt.subplots(figsize=(12.5,5.2),layout='constrained')
names=['Original documented observations','Resolved observations with engineered fields','Country-level observations','Common complete-feature cohort','Confirmed named causes in that cohort']
counts=[7183,4915,632,512,71]
ax.barh(range(5),counts,color=[BLUE,BLUE,BLUE,PURPLE,ORANGE],height=.62)
ax.set_yticks(range(5),names);ax.invert_yaxis();ax.set_xlim(0,8200);ax.set_xlabel('Outage observations')
for i,n in enumerate(counts):ax.text(n+90,i,f'{n:,}',va='center',weight='bold',fontsize=17)
ax.set_title('Dataset construction and the final modeling cohort',loc='left',pad=16)
save(fig,'dataset_funnel.png','raw documentation; IODA-outage-features.csv; comparative_clustering/cohort.csv')

# 2. Cause coverage and binary coverage use the same 512 rows, different labels.
fig,axes=plt.subplots(1,2,figsize=(13.5,4.4),layout='constrained')
cause_names=['Exams','Cable cuts','Generic technical','Government ordered','Maintenance','Power outage']
axes[0].barh(cause_names,causes.to_numpy(),color=BLUE);axes[0].invert_yaxis();axes[0].set_xlim(0,45)
for i,n in enumerate(causes):axes[0].text(n+.5,i,str(n),va='center',weight='bold')
axes[0].set_title('71 confirmed named causes');axes[0].set_xlabel('Confirmed observations')
cats=['Named cause','Strict binary target'];segments=[[71,0,441],[92,31,389]]
for i,(name,v) in enumerate(zip(cats,segments)):
    left=0
    for j,(count,col) in enumerate(zip(v,[BLUE,ORANGE,GRAY])):
        if count:axes[1].barh(i,count,left=left,color=col);axes[1].text(left+count/2,i,str(count),ha='center',va='center',weight='bold',color='white' if j==0 else INK)
        left+=count
axes[1].set_yticks(range(2),cats);axes[1].invert_yaxis();axes[1].set_xlim(0,512)
axes[1].set_title('Different targets in the same 512 observations');axes[1].set_xlabel('Observations')
axes[1].text(.02,-.35,'Named cause: confirmed / unknown\nBinary: positive / negative / unknown',transform=axes[1].transAxes,fontsize=12)
save(fig,'label_coverage.png','comparative_clustering/cohort.csv')

# 3. Explicitly conceptual figure, with no invented experimental trace.
fig,ax=plt.subplots(figsize=(12,4.6),layout='constrained')
t=np.array([-1,0,0,1,1,2,2,3,3,4]);bgp=np.array([100,100,55,55,40,40,55,55,100,100]);ap=np.array([100,100,35,35,25,25,35,35,100,100])
ax.plot(t,bgp,c=BLUE,lw=3,label='BGP (conceptual)');ax.plot(t,ap,c=ORANGE,lw=3,label='Active Probing (conceptual)')
ax.axhline(100,c='gray',ls='--',lw=1);ax.axhline(80,c='gray',ls=':',lw=1)
ax.axvspan(0,3,color=PURPLE,alpha=.08)
ax.annotate('Typical drop per signal\n100 × (1 − event median / baseline)',(.5,55),(.15,119),arrowprops=dict(arrowstyle='->'),fontsize=13)
ax.annotate('Deepest sustained drop\n(from lowest 30-minute median)',(1.5,25),(2.2,8),arrowprops=dict(arrowstyle='->'),fontsize=13)
ax.annotate('',(0,72),(3,72),arrowprops=dict(arrowstyle='<->',color=INK))
ax.text(1.5,84,'Longest depressed run per signal',ha='center',fontsize=12)
ax.text(1.5,46,'Shared depressed bins /\nany depressed bins = overlap',ha='center',fontsize=12)
ax.set_ylim(0,145);ax.set_xlim(-.8,4);ax.set_yticks([80,100],['80% threshold','Baseline']);ax.set_xticks([])
ax.set_xlabel('Illustrative elapsed time');ax.legend(loc='upper right',fontsize=11)
ax.set_title('Seven signal dimensions: two drops, two deepest drops, two durations, one overlap',fontsize=16)
save(fig,'seven_feature_illustration.png','docs/outage-feature-dataset.md','Conceptual illustration, not observed data')

# 4. Method matrix, avoiding decorative graphics.
fig,ax=plt.subplots(figsize=(10.8,3.6),layout='constrained');ax.axis('off')
tbl=ax.table(cellText=[['Ward','7 dimensions','4 dimensions','11 dimensions'],['Complete','7 dimensions','4 dimensions','11 dimensions'],['GMM','7 dimensions','4 dimensions','11 dimensions']],colLabels=['Algorithm','Signals','Timing','Combined'],cellLoc='center',loc='center')
tbl.auto_set_font_size(False);tbl.set_fontsize(17);tbl.scale(1,2.15)
for (i,j),cell in tbl.get_celld().items():
    cell.set_edgecolor('#dddddd')
    if i==0:cell.set_facecolor('#eaf1fa');cell.set_text_props(weight='bold')
ax.set_title('Same 512 observations; eight clusters/components in every comparison',pad=18)
save(fig,'experiment_matrix.png','final_clustering_evaluation/evaluation.csv; final_study.py','Methodological diagram')

# 5. Earlier scope experiment: extract values from its saved report, no refitting.
fig,ax=plt.subplots(figsize=(11,4.5),layout='constrained');scope_data={}
for name,label,col in [('shape_country','Country only (552 rows; 126 labels)',BLUE),('shape_all','All scopes (4,098 rows; 222 labels)',ORANGE)]:
    tab=section_table('results/clustering_report.md',f'## Run: `{name}`','### Ward k sweep')
    for c in ['k','ami_strict']:tab[c]=pd.to_numeric(tab[c],errors='coerce')
    tab=tab[tab.k.between(3,8)];scope_data[name]=tab[['k','ami_strict']].to_dict('records')
    ax.plot(tab.k,tab.ami_strict,'o-',lw=2.5,c=col,label=label)
ax.set_ylim(0,.24);ax.set_xticks(range(3,9));ax.set_ylabel('AMI with strict binary shutdown labels');ax.set_xlabel('Ward cut: number of clusters')
ax.set_title('Earlier 11-signal-feature experiment: scope changes the comparison');ax.legend(fontsize=12)
save(fig,'earlier_scope_comparison.png','results/clustering_report.md: shape_country and shape_all')

# 6. Load the saved tree; truncation exposes eight clusters rather than 512 leaves.
tree=joblib.load(COMP/'models/complete_signal_tree.joblib');cluster=cut_tree(tree,n_clusters=8).ravel();_,nodes=to_tree(tree,rd=True)
assert (cluster==0).sum()==54 and (cluster==2).sum()==225
fig,ax=plt.subplots(figsize=(13.8,5),layout='constrained')
def label_leaf(i):
    node=nodes[i];c=int(np.unique(cluster[node.pre_order()])[0]);note={0:'Exam-associated',2:'Cable-associated'}.get(c,'')
    return f'C{c}: {node.count}'+('\n'+note if note else '')
height=(tree[-8,2]+tree[-7,2])/2
dendrogram(tree,truncate_mode='lastp',p=8,leaf_label_func=label_leaf,ax=ax,color_threshold=height,above_threshold_color=BLUE)
ax.axhline(height,color=ORANGE,ls='--',label='Eight-cluster cut');ax.set_ylabel('Complete-linkage distance');ax.set_xlabel('Cluster ID: number of observations')
ax.set_title('Candidate cause-associated branches in the seven-signal hierarchy');ax.legend(fontsize=12)
for tick in ax.get_xticklabels():
    if 'Exam-associated' in tick.get_text():tick.set_color(BLUE);tick.set_weight('bold')
    if 'Cable-associated' in tick.get_text():tick.set_color(ORANGE);tick.set_weight('bold')
save(fig,'complete_eight_cluster_tree.png','comparative_clustering/models/complete_signal_tree.joblib; final_clustering_evaluation/branch_characterization.csv')

# 7. Confirmed examples only, with availability in a separate small panel.
agg=read('results/final_clustering_evaluation/aggregate_traces.csv');agg=agg[agg.group.eq('confirmed_target')]
fig,axes=plt.subplots(2,2,figsize=(13.5,6),layout='constrained',gridspec_kw={'height_ratios':[3,1]})
for j,(cause,title,n) in enumerate([('exams','Confirmed exams',39),('cable-cut','Confirmed cable cuts',14)]):
    for signal,color,label in [('bgp',BLUE,'BGP'),('ping-slash24',ORANGE,'Active Probing')]:
        g=agg[agg.cause.eq(cause)&agg.signal.eq(signal)].sort_values('minute')
        axes[0,j].plot(g.minute,g['median'],c=color,lw=2.5,label=label)
        axes[0,j].fill_between(g.minute,g.q25,g.q75,color=color,alpha=.18)
        axes[1,j].plot(g.minute,g.n,c=color,lw=2)
    axes[0,j].set_title(f'{title} (labels n={n})');axes[0,j].axvline(0,color='gray',ls='--');axes[0,j].set_ylim(0,130)
    axes[0,j].set_ylabel('Signal (% of pre-event median)');axes[0,j].legend(fontsize=12)
    axes[1,j].set_ylim(0,n+2);axes[1,j].set_yticks([0,13 if cause=='cable-cut' else 39]);axes[1,j].set_ylabel('Available n')
    axes[1,j].set_xlabel('Minutes from documented onset')
fig.suptitle('Median normalized measurements; shading shows the interquartile range',fontsize=17)
save(fig,'confirmed_aggregate_traces.png','final_clustering_evaluation/aggregate_traces.csv')

# 8. Geographic examples: actual cached trace values, no data interpolation.
curves=read('results/final_clustering_evaluation/aligned_signal_measurements.csv');reps=read('results/final_clustering_evaluation/trace_representatives.csv')
def trace_panel(ax,record):
    e=cohort[cohort.event_id.eq(record.event_id)].iloc[0]
    for signal,color,label in [('bgp',BLUE,'BGP'),('ping-slash24',ORANGE,'Active Probing')]:
        g=curves[curves.event_id.eq(record.event_id)&curves.signal.eq(signal)]
        ax.plot(g.minute,pd.to_numeric(g.normalized,errors='coerce'),c=color,lw=2,label=label)
    end=(pd.Timestamp(e.end_utc)-pd.Timestamp(e.start_utc)).total_seconds()/60
    ax.axvspan(0,end,color=GRAY,alpha=.16);ax.axvline(0,c='gray',ls='--',lw=.8);ax.axvline(end,c='gray',ls='--',lw=.8)
    ax.set_xlim(-60,360);ax.set_ylim(0,130);ax.set_title(f'{record.country}: {record.day}',fontsize=15);ax.set_xticks([0,180,360])
fig,axes=plt.subplots(2,3,figsize=(14,6),layout='constrained')
main_examples=pd.concat([reps[reps.cause.eq('exams')].drop_duplicates('country').iloc[[1,0,2]],reps[reps.cause.eq('cable-cut')].head(3)])
for ax,e in zip(axes.ravel(),main_examples.itertuples()):trace_panel(ax,e)
for ax in axes[:,0]:ax.set_ylabel('Signal (% baseline)')
for ax in axes[1]:ax.set_xlabel('Minutes from onset')
axes[0,0].legend(fontsize=10,ncol=2,loc='upper left');fig.suptitle('Exams: Syria, Iraq, Tajikistan. Cable cuts: Bolivia, Djibouti, Egypt',fontsize=17)
save(fig,'geographic_examples.png','final_clustering_evaluation/trace_representatives.csv; aligned_signal_measurements.csv; comparative_clustering/cohort.csv')
fig,axes=plt.subplots(1,4,figsize=(15,3.4),layout='constrained')
for ax,e in zip(axes,reps[reps.cause.eq('cable-cut')].itertuples()):trace_panel(ax,e);ax.set_xlabel('Minutes from onset')
axes[0].set_ylabel('Signal (% baseline)');axes[0].legend(fontsize=10)
save(fig,'four_country_cable_examples.png','final_clustering_evaluation/trace_representatives.csv; aligned_signal_measurements.csv')

# 9. Exactly six signal-only overlap comparisons.
over=read('results/final_clustering_evaluation/membership_overlap.csv').query("configuration=='signal'")
vals=np.array([[over[(over.cause==c)&(over.left==a)&(over.right==b)].jaccard.iloc[0] for a,b in [('ward','complete'),('ward','gmm'),('complete','gmm')]] for c in ['exams','cable-cut']])
fig,ax=plt.subplots(figsize=(10,3.3),layout='constrained');im=ax.imshow(vals,cmap='Blues',vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(3),['Ward / Complete','Ward / GMM','Complete / GMM']);ax.set_yticks([0,1],['Exam branch','Cable-cut branch'])
for i in range(2):
    for j in range(3):ax.text(j,i,f'{vals[i,j]:.3f}',ha='center',va='center',fontsize=24,color='white' if vals[i,j]>.75 else INK)
fig.colorbar(im,ax=ax,label='Membership Jaccard');ax.set_title('Agreement on individual observations in signal-only branches')
save(fig,'signal_membership_overlap.png','final_clustering_evaluation/membership_overlap.csv')

# 10. Corrected held-out accuracy and minority-cause context.
fig,axes=plt.subplots(1,2,figsize=(13.5,5),layout='constrained',gridspec_kw={'width_ratios':[3,1.35]})
algorithms=['ward','complete','gmm'];configs=['signal','temporal','combined'];colors=[BLUE,ORANGE,PURPLE]
x=np.arange(3);baseline=read('results/final_clustering_evaluation/majority_baseline.csv').accuracy.iloc[0]
for j,(config,color) in enumerate(zip(configs,colors)):
    sub=ev[ev.configuration.eq(config)].set_index('algorithm').loc[algorithms]
    bars=axes[0].bar(x+(j-1)*.24,sub.accuracy*100,.24,color=color,label={'signal':'Signals','temporal':'Timing','combined':'Combined'}[config])
    axes[0].bar_label(bars,fmt='%.1f',fontsize=12,padding=3)
axes[0].axhline(baseline*100,c=INK,ls='--',label=f'Training-majority baseline {baseline:.1%}')
axes[0].set_xticks(x,['Ward','Complete','GMM']);axes[0].set_ylim(0,100);axes[0].set_ylabel('Accuracy (%) on 71 confirmed causes');axes[0].legend(fontsize=11,loc='upper left',ncol=2)
timing=ev.query("configuration=='temporal'").set_index('algorithm').loc[algorithms]
b=axes[1].bar(range(3),timing.balanced_accuracy*100,color=ORANGE);axes[1].bar_label(b,fmt='%.1f',padding=3)
axes[1].set_xticks(range(3),['Ward','Complete','GMM'],rotation=25);axes[1].set_ylim(0,100);axes[1].set_ylabel('Balanced accuracy (%)');axes[1].set_title('Timing only')
fig.suptitle('Country-held-out six-cause assignment: corrected final results',fontsize=18)
save(fig,'corrected_heldout_comparison.png','final_clustering_evaluation/evaluation.csv; majority_baseline.csv; heldout_predictions.csv')

# 11. Targeted ablation with temporal comparator from the separate saved table.
ab=read('results/final_clustering_evaluation/temporal_ablation.csv').query("algorithm=='complete'").set_index('configuration')
levels=['signal','duration','start_hour','recurrence','combined'];values=[ab.loc[c,'accuracy'] for c in levels]+[timing.loc['complete','accuracy']]
fig,ax=plt.subplots(figsize=(12,4.6),layout='constrained')
bars=ax.barh(['Signals','Signals + duration','Signals + local start hour','Signals + recurrence','Signals + all timing','Timing only'],np.array(values)*100,color=[BLUE,PURPLE,PURPLE,PURPLE,PURPLE,ORANGE])
ax.invert_yaxis();ax.bar_label(bars,fmt='%.1f%%',padding=5);ax.set_xlim(0,90);ax.set_xlabel('Held-out cause accuracy (%) on the same 71 labels');ax.set_title('Complete linkage: contributions of the temporal feature groups')
save(fig,'complete_temporal_ablation.png','final_clustering_evaluation/temporal_ablation.csv; evaluation.csv')

# 12. Top is conceptual; bottom is measured held-out cable-cut composition.
sel=read('results/final_clustering_evaluation/selective_metrics.csv').query("phase=='heldout' and configuration=='signal' and cause=='cable-cut' and method=='agreement'").sort_values('threshold')
assert sel.flagged.tolist()==[102,73,25] and sel.confirmed.tolist()==[13,7,0]
fig=plt.figure(figsize=(14,6.5),layout='constrained');grid=fig.add_gridspec(2,2,height_ratios=[1,2.5]);top=fig.add_subplot(grid[0,:]);top.axis('off')
steps=['Signal\nfeatures','Three model\nassignments','Training-qualified\ncause branches','Agreement\nthreshold','Suggestion\nor abstain']
for i,text in enumerate(steps):
    top.text(i*.205,.55,text,ha='left',va='center',fontsize=14)
    if i<4:top.annotate('',((i+1)*.205-.015,.55),(i*.205+.135,.55),arrowprops=dict(arrowstyle='->',color=GRAY,lw=2))
top.text(0,.03,'Conceptual workflow. Qualifying branch: at least 3 confirmed target cases and at least 70% target purity.',fontsize=12)
ax=fig.add_subplot(grid[1,0]);recall=pd.to_numeric(sel.recall);precision=pd.to_numeric(sel.precision,errors='coerce')
x=np.arange(3);a=ax.bar(x-.18,precision*100,.36,color=BLUE,label='Precision among confirmed flags');b=ax.bar(x+.18,recall*100,.36,color=ORANGE,label='Recall of 14 known cable cuts')
ax.bar_label(a,labels=['9/13','6/7',''],fontsize=13,padding=4);ax.bar_label(b,labels=['9/14','6/14','0/14'],fontsize=13,padding=4)
ax.annotate('Precision undefined\n0 confirmed flags',(2-.18,0),(1.42,48),arrowprops=dict(arrowstyle='->'),fontsize=12)
ax.set_xticks(x,['At least 1','At least 2','All 3']);ax.set_ylim(0,115);ax.set_ylabel('Percent');ax.legend(fontsize=10,loc='upper left');ax.set_title('Held-out signal-only cable suggestions')
ax=fig.add_subplot(grid[1,1]);left=0
for n,color,label in [(6,BLUE,'Confirmed cable cuts'),(1,ORANGE,'Other confirmed cause'),(66,GRAY,'Unknown cause')]:
    ax.barh(0,n,left=left,height=.25,color=color,label=f'{label}: {n}');left+=n
ax.text(36.5,.4,'73 flags at two-vote agreement',ha='center',fontsize=17,weight='bold')
ax.text(36.5,-.32,'6 / 7 precision = 85.7%\n6 / 14 recall = 42.9%',ha='center',fontsize=17)
ax.set_ylim(-.7,.8);ax.set_yticks([]);ax.set_xlim(0,73);ax.set_xlabel('Flagged observations');ax.legend(fontsize=11,loc='lower left',bbox_to_anchor=(0,-.42))
save(fig,'selective_cable_review.png','final_clustering_evaluation/selective_metrics.csv; selective_observation_decisions.csv','Conceptual top workflow; experimental lower charts')

# 13. Country confounding: display counts without a mostly-empty 30-column heatmap.
geo=read('results/final_clustering_evaluation/confirmed_cause_country_counts.csv')
fig,ax=plt.subplots(figsize=(13,4.8),layout='constrained');left={c:0 for c in geo.country_code};order=geo.groupby('country_code').observations.sum().sort_values(ascending=False).index
cause_colors=[BLUE,ORANGE,PURPLE,'#5B8C75','#A98554','#7B8794']
for cause,color in zip(['exams','cable-cut','generic-technical','government-ordered','maintenance','power-outage'],cause_colors):
    values=geo[geo.confirmed_cause.eq(cause)].set_index('country_code').observations.reindex(order,fill_value=0)
    ax.bar(order,values,bottom=[left[c] for c in order],color=color,label=cause.replace('-',' '))
    for c,n in values.items():left[c]+=n
ax.set_ylabel('Confirmed cause observations');ax.set_title('71 confirmed causes, 30 countries: one cause category per labeled country');ax.legend(fontsize=11,ncol=3)
ax.set_ylim(0,25);ax.set_yticks([0,5,10,15,20,25])
for country in ['SY','IQ']:ax.text(country,left[country]+.5,str(left[country]),ha='center',weight='bold')
save(fig,'country_cause_confounding.png','final_clustering_evaluation/confirmed_cause_country_counts.csv')

# 14/15. Complementary results parsed from their reports, never mixed with six-cause accuracy.
sup=section_table('results/supervised_report.md','## Population: `country`','**Feature ablation**')
sup=sup[sup.iloc[:,0].str.contains('random_forest')].copy()
for c in ['loco_auc','ci_lo','ci_hi']:sup[c]=pd.to_numeric(sup[c])
assert np.allclose(sup.loco_auc,[.901,.620,.824])
fig,ax=plt.subplots(figsize=(10,4.5),layout='constrained');v=sup.loco_auc.to_numpy()
bars=ax.bar(['Timing (4)','Earlier signal shape (11)','Earlier combined (15)'],v,color=[ORANGE,BLUE,PURPLE],yerr=np.array([v-sup.ci_lo.to_numpy(),sup.ci_hi.to_numpy()-v]),capsize=6)
ax.bar_label(bars,fmt='%.3f',padding=8);ax.set_ylim(0,1.12);ax.set_ylabel('Binary shutdown ROC AUC');ax.set_title('Earlier random forest: 126 labeled country observations, held out by country')
save(fig,'earlier_supervised_binary_auc.png','results/supervised_report.md: country random-forest ablation')
era=section_table('results/timing_baseline_report.md','`du_loco_auc`','')
assert float(era.loc[era.iloc[:,0].str.contains("country.*logistic"),'transfer_auc_2022plus'].iloc[0])==.885
fig,ax=plt.subplots(figsize=(10,4.2),layout='constrained')
bars=ax.barh(['Within 2018–21: country-held-out','Train 2018–21, test 2022+: country'],[.890,.885],color=[PURPLE,ORANGE]);ax.bar_label(bars,fmt='%.3f',padding=5)
ax.invert_yaxis();ax.set_xlim(0,1.05);ax.set_xlabel('Binary shutdown ROC AUC (logistic regression)');ax.set_title('Earlier timing-only transfer: separate eras, different cohorts')
save(fig,'earlier_temporal_transfer.png','results/timing_baseline_report.md: country logistic row')

fig,ax=plt.subplots(figsize=(10,4.2),layout='constrained')
ax.barh(['Loose KIO matches','Strong nationwide, short KIO matches'],[515,165],color=[GRAY,BLUE]);ax.invert_yaxis()
for i,n in enumerate([515,165]):ax.text(n+5,i,str(n),va='center',weight='bold',fontsize=18)
ax.set_xlim(0,600);ax.set_xlabel('Matches among 4,915 engineered observations');ax.set_title('Stricter matching removes 338 subnational and 12 long-record matches')
save(fig,'keepiton_match_audit.png','data/processed/observations_labeled.csv; scripts/03_build_episodes.py; scripts/04_label_observations.py')

(OUT/'figure_registry.json').write_text(json.dumps(registry,indent=2),encoding='utf8')
(OUT/'verified_presentation_values.json').write_text(json.dumps(dict(
    funnel=counts,causes=causes.to_dict(),earlier_scope=scope_data,main_seconds=[20,55,65,60,60,70,45,65,65,70,85,55,80,60,45],
    original_draft_sha256=hashes[archive.relative_to(ROOT).as_posix()]),indent=2),encoding='utf8')
print('Generated',len(registry),'figures; original Markdown preserved at',archive)
