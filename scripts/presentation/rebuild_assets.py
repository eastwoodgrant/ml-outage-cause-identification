"""Readable presentation assets from saved results. No model fits or API calls."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(sys.argv[1]).resolve();BASE=ROOT/'results/figures/final_presentation_updated'
OUT=BASE/'rebuild_2026_11_28';OUT.mkdir(exist_ok=True)
F=ROOT/'results/final_clustering_evaluation';C=ROOT/'results/comparative_clustering'
BLUE='#2A78D6';ORANGE='#EB6834';PURPLE='#7963AD';GRAY='#B8BBC0';INK='#181818'
plt.rcParams.update({'font.family':'Arial','font.size':17,'axes.titlesize':20,'axes.labelsize':17,
    'xtick.labelsize':15,'ytick.labelsize':15,'axes.spines.top':False,'axes.spines.right':False,
    'figure.facecolor':'white','savefig.facecolor':'white'})
registry=[]
def read(folder,name):return pd.read_csv(folder/name,keep_default_na=False)
def save(fig,name,source,kind='Experimental data'):
    fig.savefig(OUT/name,dpi=180,bbox_inches='tight');plt.close(fig)
    registry.append(dict(file=name,source=source,kind=kind))

# Explicitly conceptual: no simulated experimental outcomes or country-specific claims.
fig,ax=plt.subplots(figsize=(13.8,3.7),layout='constrained');ax.axis('off')
ax.text(.01,.94,'Country-held-out evaluation (conceptual Iraq example)',weight='bold',fontsize=21)
for y,label,color,items in [(.65,'All other countries',BLUE,['Fit scaler and clusters\nfrom outage features','Map clusters using\nconfirmed training causes']),
                            (.24,'Iraq held out',ORANGE,['Apply training scaler;\nassign to training clusters','Evaluate suggestions against\nconfirmed held-out causes'])]:
    ax.text(.01,y,label,color=color,fontsize=20,weight='bold',va='center')
    for x,text in zip([.36,.73],items):ax.text(x,y,text,fontsize=18,va='center')
    ax.annotate('',(.33,y),(.26,y),arrowprops=dict(arrowstyle='->',color=color,lw=2))
    ax.annotate('',(.70,y),(.65,y),arrowprops=dict(arrowstyle='->',color=color,lw=2))
ax.annotate('',(.51,.40),(.51,.48),arrowprops=dict(arrowstyle='->',color='gray',lw=2))
ax.text(.01,.01,'All observations from Iraq are excluded from scaler fitting, clustering and cause mapping.',fontsize=16)
save(fig,'country_heldout_workflow.png','final_study.py: folds, fit_predict and branch_mapping','Conceptual methodology, not a new result')

d=read(C,'cohort.csv');curves=read(F,'aligned_signal_measurements.csv');reps=read(F,'trace_representatives.csv')
fig,axes=plt.subplots(1,3,figsize=(13,3.7),layout='constrained')
for ax,country,name in zip(axes,['SY','IQ','TJ'],['Syria','Iraq','Tajikistan']):
    row=reps[reps.country.eq(country)].iloc[0];event=d[d.event_id.eq(row.event_id)].iloc[0]
    for signal,color,label in [('bgp',BLUE,'BGP'),('ping-slash24',ORANGE,'Active Probing')]:
        g=curves[curves.event_id.eq(row.event_id)&curves.signal.eq(signal)]
        ax.plot(g.minute,pd.to_numeric(g.normalized,errors='coerce'),c=color,lw=2.8,label=label)
    end=(pd.Timestamp(event.end_utc)-pd.Timestamp(event.start_utc)).total_seconds()/60
    ax.axvspan(0,end,color=GRAY,alpha=.14);ax.axvline(0,c='gray',ls='--',lw=1);ax.axvline(end,c='gray',ls='--',lw=1)
    ax.axhline(100,c='gray',ls=':',lw=.8);ax.set_ylim(0,130);ax.set_xlim(-60,360)
    ax.set_xticks([0,180,360]);ax.set_xlabel('Minutes from onset');ax.set_title(name+'\n'+row.day,fontsize=19)
axes[0].set_ylabel('Signal (% baseline)');axes[0].legend(fontsize=13,ncol=1,loc='upper left')
save(fig,'three_country_exam_walkthrough.png','trace_representatives.csv; aligned_signal_measurements.csv; comparative_clustering/cohort.csv')
fig,axes=plt.subplots(1,4,figsize=(12.5,3.6),layout='constrained')
for ax,country in zip(axes,['BO','DJ','EG','MG']):
    row=reps[reps.country.eq(country)].iloc[0];event=d[d.event_id.eq(row.event_id)].iloc[0]
    for signal,color,label in [('bgp',BLUE,'BGP'),('ping-slash24',ORANGE,'Active Probing')]:
        g=curves[curves.event_id.eq(row.event_id)&curves.signal.eq(signal)]
        ax.plot(g.minute,pd.to_numeric(g.normalized,errors='coerce'),c=color,lw=2.5,label=label)
    end=(pd.Timestamp(event.end_utc)-pd.Timestamp(event.start_utc)).total_seconds()/60
    ax.axvspan(0,end,color=GRAY,alpha=.15);ax.axvline(0,c='gray',ls='--',lw=.8);ax.axvline(end,c='gray',ls='--',lw=.8)
    ax.set_ylim(0,130);ax.set_xlim(-60,360);ax.set_xticks([0,180,360]);ax.set_xlabel('Minutes',fontsize=16)
    ax.set_title(country+'\n'+row.day,fontsize=18)
axes[0].set_ylabel('Signal (% baseline)');axes[0].legend(fontsize=11,loc='lower left')
save(fig,'four_country_cable_readable.png','trace_representatives.csv; aligned_signal_measurements.csv; comparative_clustering/cohort.csv')

ev=read(F,'evaluation.csv');alg=['ward','complete','gmm'];configs=['signal','temporal','combined']
fig,ax=plt.subplots(figsize=(8.2,4.7),layout='constrained');x=np.arange(3)
for j,(config,color) in enumerate(zip(configs,[BLUE,ORANGE,PURPLE])):
    sub=ev[ev.configuration.eq(config)].set_index('algorithm').loc[alg]
    b=ax.bar(x+(j-1)*.24,sub.accuracy*100,.24,color=color,label={'signal':'Signals','temporal':'Timing','combined':'Combined'}[config])
    ax.bar_label(b,fmt='%.1f',fontsize=16,padding=3)
base=read(F,'majority_baseline.csv').accuracy.iloc[0]
ax.axhline(base*100,c=INK,ls='--',label=f'Majority baseline {base:.1%}')
ax.set_xticks(x,['Ward','Complete','GMM']);ax.set_ylim(0,100);ax.set_yticks([0,25,50,75,100]);ax.set_ylabel('Cause accuracy (%)')
ax.legend(ncol=2,fontsize=13,loc='upper left');ax.set_title('71 confirmed causes; abstentions count as errors',fontsize=17)
save(fig,'nine_heldout_accuracies.png','evaluation.csv; majority_baseline.csv; heldout_predictions.csv')

# Saved supervised report, single named estimator and independent metric axis.
fig,ax=plt.subplots(figsize=(6.9,3.7),layout='constrained')
b=ax.bar(['Signal shape\n(11 features)','Timing\n(4 features)','Combined\n(15 features)'],[.620,.901,.824],color=[BLUE,ORANGE,PURPLE],width=.65)
ax.bar_label(b,fmt='%.3f',fontsize=19,padding=5);ax.set_ylim(0,1.12);ax.set_yticks([0,.5,1]);ax.set_ylabel('Binary shutdown ROC AUC')
ax.set_title('Earlier random forest, held out by country',fontsize=18)
save(fig,'compact_supervised_auc.png','results/supervised_report.md: country random forest ablation')

fig,ax=plt.subplots(figsize=(12.2,2.1),layout='constrained');left=0
for n,color,label in [(6,BLUE,'6 confirmed cable cuts'),(1,ORANGE,'1 other confirmed cause'),(66,GRAY,'66 unknown causes')]:
    ax.barh(0,n,left=left,height=.5,color=color,label=label);left+=n
ax.set_xlim(0,73);ax.set_yticks([]);ax.set_xlabel('73 flagged observations at two-algorithm signal agreement')
ax.legend(loc='upper center',bbox_to_anchor=(.5,1.55),ncol=3,fontsize=18)
ax.set_ylim(-.6,.6);ax.text(40,0,'Unknown causes remain unvalidated',ha='center',va='center',fontsize=20,weight='bold')
save(fig,'two_vote_flag_composition.png','selective_metrics.csv; selective_observation_decisions.csv')

# Backup diagnostics are enlarged single-topic figures rather than dense multipanel grids.
scores=read(C,'all_scores.csv');sig=scores[scores.configuration.eq('signal')]
fig,axes=plt.subplots(1,2,figsize=(12,4),layout='constrained')
for algorithm,color in zip(alg,[BLUE,ORANGE,PURPLE]):
    g=sig[sig.algorithm.eq(algorithm)]
    if algorithm=='gmm':g=g[g.covariance.eq('diag')]
    g=g.sort_values('k')
    for ax,key in zip(axes,['silhouette','cause_ami']):ax.plot(g.k,g[key],c=color,lw=2,label='GMM (diagonal)' if algorithm=='gmm' else algorithm.title())
for ax,title in zip(axes,['Signal-space separation','Descriptive confirmed-cause agreement']):
    ax.axvline(8,c='gray',ls='--',lw=1);ax.set_xlabel('Clusters / components');ax.set_title(title,fontsize=18);ax.set_xticks([2,8,16,24])
axes[0].set_ylabel('Silhouette');axes[1].set_ylabel('Cause AMI');axes[0].legend(fontsize=13)
save(fig,'signal_cut_diagnostics.png','comparative_clustering/all_scores.csv; diagonal covariance held fixed for this GMM diagnostic')

gmm=read(C,'gmm_scores.csv').query("configuration=='signal'")
fig,ax=plt.subplots(figsize=(10.8,3.8),layout='constrained')
for cov,color in zip(['diag','tied','full'],[BLUE,ORANGE,PURPLE]):
    g=gmm[gmm.covariance.eq(cov)].sort_values('k');ax.plot(g.k,g.bic,c=color,lw=2,label=cov)
ax.axvline(8,c='gray',ls='--',lw=1);ax.set_xlabel('Components');ax.set_ylabel('BIC (lower is preferred)');ax.legend(fontsize=15);ax.set_title('Signal-only covariance diagnostics; compare within this feature space',fontsize=18)
save(fig,'signal_gmm_bic.png','comparative_clustering/gmm_scores.csv')

per=read(F,'per_cause_metrics.csv').query("configuration=='temporal'")
fig,axes=plt.subplots(1,2,figsize=(12.3,4.2),layout='constrained')
causes=['exams','cable-cut','generic-technical','government-ordered','maintenance','power-outage'];labels=['Exams','Cable','Technical','Government','Maintenance','Power']
for j,(a,color) in enumerate(zip(alg,[BLUE,ORANGE,PURPLE])):
    g=per[per.algorithm.eq(a)].set_index('cause').loc[causes]
    for ax,key in zip(axes,['precision','recall']):ax.bar(np.arange(6)+(j-1)*.24,g[key],.24,color=color,label='GMM' if a=='gmm' else a.title())
for ax,key in zip(axes,['Precision','Recall']):
    ax.set_xticks(range(6),labels,rotation=30,ha='right');ax.set_ylim(0,1.15);ax.set_title('Timing-only '+key,fontsize=18);ax.set_yticks([0,.5,1])
axes[0].legend(ncol=3,fontsize=12);save(fig,'temporal_per_cause.png','per_cause_metrics.csv: temporal-only subset, six classes')

cm=pd.read_csv(F/'confusion_complete_temporal.csv',index_col=0).iloc[:6]
fig,ax=plt.subplots(figsize=(10.5,4.6),layout='constrained');im=ax.imshow(cm,cmap='Blues',aspect='auto')
ax.set_xticks(range(7),['Exam','Cable','Tech','Gov','Maint','Power','Abstain']);ax.set_yticks(range(6),labels)
for i in range(6):
    for j in range(7):ax.text(j,i,str(cm.iloc[i,j]),ha='center',va='center',fontsize=19,color='white' if cm.iloc[i,j]>20 else INK)
ax.set_xlabel('Provisional assigned cause');ax.set_ylabel('Confirmed cause');ax.set_title('Complete / timing: 71 confirmed observations',fontsize=20)
save(fig,'complete_timing_confusion.png','confusion_complete_temporal.csv; abbreviations explained in notes')

cuts=read(F,'neighboring_cuts.csv');tab=cuts[['k','cause','total','confirmed','hits','jaccard']].copy()
tab['jaccard']=tab.jaccard.map(lambda v:f'{v:.3f}')
fig,ax=plt.subplots(figsize=(12,3.7),layout='constrained');ax.axis('off')
t=ax.table(cellText=tab.values,colLabels=['Cut','Candidate branch','Members','Known causes','Target hits','Jaccard vs 8'],cellLoc='center',loc='center')
t.auto_set_font_size(False);t.set_fontsize(17);t.scale(1,1.9)
for (i,j),cell in t.get_celld().items():
    cell.set_edgecolor('#dddddd')
    if i==0:cell.set_facecolor('#eaf1fa');cell.set_text_props(weight='bold')
save(fig,'neighboring_cut_memberships.png','neighboring_cuts.csv')

geo=read(F,'confirmed_cause_country_counts.csv');order=geo.groupby('country_code').observations.sum().sort_values(ascending=False).index
fig,ax=plt.subplots(figsize=(13.4,3.5),layout='constrained');left=np.zeros(len(order))
for cause,color in zip(['exams','cable-cut','generic-technical','government-ordered','maintenance','power-outage'],[BLUE,ORANGE,PURPLE,'#5B8C75','#A98554','#7B8794']):
    v=geo[geo.confirmed_cause.eq(cause)].set_index('country_code').observations.reindex(order,fill_value=0).to_numpy()
    ax.bar(order,v,bottom=left,color=color,label=cause.replace('-',' '));left+=v
ax.set_ylim(0,26);ax.set_yticks([0,10,20]);ax.set_ylabel('Confirmed causes');ax.tick_params(axis='x',labelsize=16)
plt.setp(ax.get_xticklabels(),rotation=40,ha='right')
for cc,n in [('SY',21),('IQ',17)]:ax.text(cc,n+.4,str(n),ha='center',fontsize=18,weight='bold')
ax.legend(ncol=3,fontsize=13,loc='upper right');ax.set_title('One confirmed cause category per labeled country',fontsize=19)
save(fig,'compact_country_confounding.png','confirmed_cause_country_counts.csv')

# Wide source charts preserve classroom-sized labels at the final slide placement.
fig,ax=plt.subplots(figsize=(12.2,3.5),layout='constrained')
names=['Original documentation','Resolved, engineered records','Country observations','Common complete cohort','Confirmed named causes'];counts=[7183,4915,632,512,71]
ax.barh(range(5),counts,color=[BLUE,BLUE,BLUE,PURPLE,ORANGE],height=.62)
ax.set_yticks(range(5),names);ax.invert_yaxis();ax.set_xlim(0,8200);ax.set_xlabel('Outage observations')
for i,n in enumerate(counts):ax.text(n+100,i,f'{n:,}',va='center',fontsize=20,weight='bold')
save(fig,'wide_dataset_funnel.png','raw documentation; IODA-outage-features.csv; comparative_clustering/cohort.csv')

fig,axes=plt.subplots(1,2,figsize=(12.2,3.4),layout='constrained')
causes=['Exams','Cable cuts','Technical','Government','Maintenance','Power'];v=[39,14,9,4,3,2]
axes[0].barh(causes,v,color=BLUE);axes[0].invert_yaxis();axes[0].set_xlim(0,45);axes[0].set_title('71 confirmed causes',fontsize=20)
for i,n in enumerate(v):axes[0].text(n+.4,i,str(n),va='center',fontsize=18,weight='bold')
axes[0].set_xlabel('Observations')
for i,values in enumerate([[71,0,441],[92,31,389]]):
    left=0
    for j,(n,col) in enumerate(zip(values,[BLUE,ORANGE,GRAY])):
        if n:
            axes[1].barh(i,n,left=left,color=col,height=.6)
            axes[1].text(left+n/2,i,str(n),va='center',ha='center',fontsize=18,color='white' if j==0 else INK,weight='bold')
        left+=n
axes[1].set_yticks([0,1],['Named cause','Binary target']);axes[1].invert_yaxis();axes[1].set_xlim(0,512)
axes[1].set_title('Same 512 observations',fontsize=20);axes[1].set_xlabel('Blue: known/positive; orange: negative; gray: unknown',fontsize=13)
save(fig,'wide_label_coverage.png','comparative_clustering/cohort.csv')

fig,ax=plt.subplots(figsize=(12.2,3.35),layout='constrained')
t=np.array([-1,0,0,1,1,2,2,3,3,4]);bgp=[100,100,55,55,40,40,55,55,100,100];ap=[100,100,35,35,25,25,35,35,100,100]
ax.plot(t,bgp,c=BLUE,lw=3,label='BGP');ax.plot(t,ap,c=ORANGE,lw=3,label='Active Probing')
ax.axhline(100,c='gray',ls='--',lw=1);ax.axhline(80,c='gray',ls=':',lw=1);ax.axvspan(0,3,color=PURPLE,alpha=.06)
ax.annotate('Typical relative drop',(.5,55),(.1,131),arrowprops=dict(arrowstyle='->'),fontsize=18)
ax.annotate('Deepest 30-minute loss',(1.5,25),(2.25,6),arrowprops=dict(arrowstyle='->'),fontsize=17)
ax.annotate('',(0,75),(3,75),arrowprops=dict(arrowstyle='<->'))
ax.text(1.5,84,'Longest depressed run',ha='center',fontsize=17);ax.text(1.5,61,'Shared / any depressed bins: overlap',ha='center',fontsize=16)
ax.set_ylim(0,155);ax.set_xlim(-.6,4);ax.set_yticks([80,100],['80% threshold','Baseline']);ax.set_xticks([]);ax.set_xlabel('Conceptual elapsed time; no experimental observation')
ax.legend(loc='upper right',ncol=2,fontsize=15)
save(fig,'wide_seven_features.png','docs/outage-feature-dataset.md','Conceptual illustration only')

import joblib
from scipy.cluster.hierarchy import dendrogram,to_tree,cut_tree
tree=joblib.load(C/'models/complete_signal_tree.joblib');cluster=cut_tree(tree,n_clusters=8).ravel();_,nodes=to_tree(tree,rd=True)
fig,ax=plt.subplots(figsize=(12.2,3.5),layout='constrained');height=(tree[-8,2]+tree[-7,2])/2
def leaf(i):
    node=nodes[i];c=int(np.unique(cluster[node.pre_order()])[0]);name={0:'Exam',2:'Cable'}.get(c,'')
    return f'C{c}: {node.count}'+('\n'+name if name else '')
dendrogram(tree,truncate_mode='lastp',p=8,leaf_label_func=leaf,leaf_font_size=17,ax=ax,color_threshold=height,above_threshold_color=BLUE)
ax.axhline(height,c=ORANGE,ls='--');ax.set_ylabel('Complete-linkage distance');ax.set_xlabel('Cluster ID: members; names mark candidate associations')
for tick in ax.get_xticklabels():
    if 'Exam' in tick.get_text():tick.set_color(BLUE);tick.set_weight('bold')
    if 'Cable' in tick.get_text():tick.set_color(ORANGE);tick.set_weight('bold')
save(fig,'wide_eight_cluster_tree.png','comparative_clustering/models/complete_signal_tree.joblib; branch_characterization.csv')

agg=read(F,'aggregate_traces.csv').query("group=='confirmed_target'")
fig,axes=plt.subplots(1,2,figsize=(12.2,3.5),layout='constrained')
for ax,cause,title in zip(axes,['exams','cable-cut'],['Exams: 39 labels; 39 per bin','Cable cuts: 14 labels; 13 per bin']):
    for signal,color,label in [('bgp',BLUE,'BGP'),('ping-slash24',ORANGE,'Active Probing')]:
        g=agg[agg.cause.eq(cause)&agg.signal.eq(signal)]
        ax.plot(g.minute,g['median'],c=color,lw=2.8,label=label);ax.fill_between(g.minute,g.q25,g.q75,color=color,alpha=.18)
    ax.axvline(0,c='gray',ls='--');ax.set_ylim(0,130);ax.set_yticks([0,50,100]);ax.set_xticks([0,180,360]);ax.set_xlabel('Minutes from onset');ax.set_title(title,fontsize=18)
axes[0].set_ylabel('Signal (% baseline)');axes[0].legend(ncol=2,fontsize=14,loc='upper right')
save(fig,'wide_confirmed_aggregate.png','aggregate_traces.csv; constant per-bin support checked; shading is IQR')

over=read(F,'membership_overlap.csv').query("configuration=='signal'")
values=np.array([[over[over.cause.eq(cause)&over.left.eq(a)&over.right.eq(b)].jaccard.iloc[0] for a,b in [('ward','complete'),('ward','gmm'),('complete','gmm')]] for cause in ['exams','cable-cut']])
fig,ax=plt.subplots(figsize=(7.8,3.1),layout='constrained');im=ax.imshow(values,cmap='Blues',vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(3),['Ward / Complete','Ward / GMM','Complete / GMM']);ax.set_yticks([0,1],['Exams','Cable cuts'])
for i in range(2):
    for j in range(3):ax.text(j,i,f'{values[i,j]:.3f}',ha='center',va='center',fontsize=26,color='white' if values[i,j]>.75 else INK)
fig.colorbar(im,ax=ax,label='Jaccard')
save(fig,'compact_signal_jaccard.png','membership_overlap.csv')

# Preserve source fingerprints for the new revision separately from the earlier presentation.
files=[F/n for n in ['evaluation.csv','per_cause_metrics.csv','heldout_predictions.csv','selective_metrics.csv','membership_overlap.csv','aggregate_traces.csv','aligned_signal_measurements.csv','signature_feature_statistics.csv','branch_characterization.csv','neighboring_cuts.csv']]
files += [C/'cohort.csv',C/'all_scores.csv',C/'gmm_scores.csv',ROOT/'results/supervised_report.md']
hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
f=OUT/'research_source_hashes.json'
if f.exists():assert json.loads(f.read_text())==hashes,'Research source hashes changed'
else:f.write_text(json.dumps(hashes,indent=2),encoding='utf8')
(OUT/'figure_registry.json').write_text(json.dumps(registry,indent=2),encoding='utf8')
print('Prepared',len(registry),'new/revised figures without fitting models.')
