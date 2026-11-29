"""Final evaluation built on the completed comparative study."""
from pathlib import Path
from itertools import combinations
import sys, json, hashlib, subprocess, importlib.metadata
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, cut_tree, dendrogram
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix, adjusted_rand_score

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"notebooks/comparative_clustering"))
import study as prior
OUT=ROOT/"results/final_clustering_evaluation"
FIG=OUT/"figures"
CACHE=OUT/"fold_cache_unique_majority"
for p in (OUT,FIG,CACHE): p.mkdir(parents=True,exist_ok=True)
CONFIGS=dict(prior.CONFIGS)
CONFIGS.update(duration=prior.SIGNAL+["documented_duration_log"],
               start_hour=prior.SIGNAL+["hour_sin","hour_cos"],
               recurrence=prior.SIGNAL+["recurrence_24h"])
CAUSES=["exams","cable-cut","generic-technical","government-ordered","maintenance","power-outage"]
ALGORITHMS=["ward","complete","gmm"]
TARGETS=["exams","cable-cut"]

def read(name): return pd.read_csv(OUT/name,keep_default_na=False)
def save(name,data): data.to_csv(OUT/name,index=False)
def data():
    d=prior.frame()
    d["confirmed_cause"]=d.confirmed_cause.fillna("")
    return d
def matrix(d,config,train=None):
    x=d[CONFIGS[config]].astype(float).copy()
    t=(train if train is not None else d)[CONFIGS[config]].astype(float).copy()
    for c in prior.DURATIONS:
        if c in x: x[c]=np.log1p(x[c]); t[c]=np.log1p(t[c])
    cols=[c for c in x if c!="recurrence_24h"]
    scale=StandardScaler().fit(t[cols])
    x[cols]=scale.transform(x[cols])
    return x.to_numpy()

def audit():
    d=data()
    manifest=json.loads((prior.OUT/"manifest.json").read_text())
    for path,h in manifest["input_hashes"].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h
    assert len(d)==d.event_id.nunique()==512
    scores,a=prior.all_results()
    assert len(scores)==345 and len(a)==345*512
    for row in prior.read("model_summary.csv").query("role=='eight' and algorithm=='gmm'").itertuples():
        model=joblib.load(prior.MODELS/f"gmm_{row.configuration}_8_{row.covariance}.joblib")
        assert np.array_equal(model.predict(matrix(d,row.configuration)),prior.membership(a,row,d))
    findings=[
        ("cohort","512 unique events and all nine configurations share the same rows"),
        ("features","Signed drops, single log1p durations, continuous z-scores, recurrence binary"),
        ("labels","71 named confirmed causes, six categories. Unknowns remain unknown"),
        ("geography","No within-country cause diversity; permutations cannot resolve confounding"),
        ("mapping","Earlier majority ties used row order; final mappings abstain on ties. A 1/1/1 training tie affected 21 Syrian examples in combined Ward"),
        ("selection","All final held-out experiments fix k=8 before examining outcomes"),
        ("GMM","Saved full-cohort GMM models reproduce their stored memberships; held-out covariance selection uses training-country BIC, convergence and size only"),
        ("independence","country-day is a proxy; reliable incident IDs unavailable"),
        ("past scope","Earlier held-out results omitted temporal-only; all nine are now evaluated"),
        ("recurrence","Uses future records; inference is retrospective"),
    ]
    save("implementation_audit.csv",pd.DataFrame(findings,columns=["area","finding"]))
    manifest["final_base_commit"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    refs=["cohort.csv","all_assignments.csv","all_scores.csv","model_summary.csv","heldout_cause_assignments.csv"]
    manifest["reference_hashes"]={str((prior.OUT/f).relative_to(ROOT)).replace("\\","/"):
        hashlib.sha256((prior.OUT/f).read_bytes()).hexdigest() for f in refs}
    manifest["reference_code_sha256"]=hashlib.sha256(Path(prior.__file__).read_bytes()).hexdigest()
    manifest["final_code_hashes"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in Path(__file__).parent.glob("*.py")}
    for package in ("joblib","threadpoolctl","ipykernel"):
        manifest["dependencies"][package]=importlib.metadata.version(package)
    manifest["final_protocol"]={"k":8,"majority_ties":"abstain","selective_min_hits":3,
        "selective_min_purity":.7,"accuracy_bootstrap_seed":99,"accuracy_bootstrap_replicates":500,
        "precision_bootstrap_seed":83,"precision_bootstrap_replicates":300,
        "heldout_gmm_seed":17,"heldout_gmm_n_init":3}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    return read("implementation_audit.csv")

def branch_mapping(train,y):
    labeled=train.assign(cluster=y).query("confirmed_cause != ''")
    majority={}
    branches={}
    for c,g in labeled.groupby("cluster"):
        counts=g.confirmed_cause.value_counts()
        winners=counts[counts.eq(counts.max())].index
        majority[int(c)]=winners[0] if len(winners)==1 else "abstain"
    for cause in TARGETS:
        candidates=[]
        for c,g in labeled.groupby("cluster"):
            hits=int(g.confirmed_cause.eq(cause).sum())
            purity=hits/len(g)
            if hits>=3 and purity>=.7:
                candidates.append((hits,purity,-int(c),int(c)))
        branches[cause]=max(candidates)[-1] if candidates else None
    return majority,branches

def fit_predict(train,test,config,algorithm):
    x,z=matrix(train,config),matrix(test,config,train)
    if algorithm=="gmm":
        fits=[]
        for cov in prior.COVS:
            m,_=prior.gmm_fit(x,8,cov)
            y=m.predict(x)
            sizes=np.bincount(y,minlength=8)
            fits.append((not m.converged_,sizes.min()<5,m.bic(x),m))
        model=min(fits,key=lambda q:q[:3])[-1]
        y=model.predict(x)
        return y,model.predict(z),model.predict_proba(z).max(axis=1),model.covariance_type
    y=cut_tree(linkage(x,method=algorithm),n_clusters=8).ravel()
    values=[]
    for c in range(8):
        g=x[y==c]
        if algorithm=="ward":
            v=len(g)/(len(g)+1)*((z-g.mean(axis=0))**2).sum(axis=1)
        else:
            v=np.sqrt(((z[:,None]-g[None,:])**2).sum(axis=2)).max(axis=1)
        values.append(v)
    return y,np.argmin(np.column_stack(values),axis=1),np.full(len(test),np.nan),"none"

def folds(config,algorithm):
    file=CACHE/f"{algorithm}_{config}.csv"
    if file.exists(): return read(file.relative_to(OUT))
    d=data()
    countries=sorted(d.loc[d.confirmed_cause.ne(""),"country_code"].unique())
    rows=[]
    for country in countries:
        train=d[d.country_code.ne(country)].copy()
        test=d[d.country_code.eq(country)].copy()
        assert set(train.event_id).isdisjoint(test.event_id)
        y,z,confidence,cov=fit_predict(train,test,config,algorithm)
        majority,branches=branch_mapping(train,y)
        counts=train.loc[train.confirmed_cause.ne(""),"confirmed_cause"].value_counts()
        base=sorted(counts[counts.eq(counts.max())].index)[0]
        for i,e in enumerate(test.itertuples()):
            rows.append(dict(event_id=e.event_id,country=e.country_code,truth=e.confirmed_cause,
                algorithm=algorithm,configuration=config,predicted=majority.get(int(z[i]),"abstain"),
                baseline=base,cluster=int(z[i]),confidence=confidence[i],covariance=cov,
                exams_vote=branches["exams"] is not None and z[i]==branches["exams"],
                cable_vote=branches["cable-cut"] is not None and z[i]==branches["cable-cut"]))
    result=pd.DataFrame(rows)
    save(file.relative_to(OUT),result)
    print("Completed folds",algorithm,config,flush=True)
    return result

def signatures():
    d=data();masks,branches=full_memberships()
    rows=[]
    for cause in TARGETS:
        mask=masks["complete","signal",cause]
        for label,use in [("confirmed_target",d.confirmed_cause.eq(cause).to_numpy()),
                          ("all_branch_members",mask),("outside_branch",~mask)]:
            group=d[use]
            for feature in prior.SIGNAL+["duration_h","local_start_hour","recurrence_24h"]:
                rows.append(dict(cause=cause,group=label,feature=feature,n=len(group),
                    median=group[feature].median(),q25=group[feature].quantile(.25),
                    q75=group[feature].quantile(.75),mean=group[feature].mean(),
                    confirmed=int(group.confirmed_cause.ne("").sum()),
                    countries=group.country_code.nunique(),country_days=group.country_day_proxy.nunique()))
    save("signature_feature_statistics.csv",pd.DataFrame(rows))
    fig,axes=plt.subplots(2,3,figsize=(13,7),layout="constrained")
    for i,cause in enumerate(TARGETS):
        mask=masks["complete","signal",cause]
        for j,feature in enumerate(["bgp_relative_drop_pct","ap_relative_drop_pct","duration_h"]):
            axes[i,j].boxplot([d.loc[d.confirmed_cause.eq(cause),feature],
                d.loc[mask,feature],d.loc[~mask,feature]],tick_labels=["Confirmed","Branch","Outside"],
                showfliers=False)
            axes[i,j].set_title(cause+"/"+feature)
    fig.savefig(FIG/"signature_feature_distributions.png",dpi=140);plt.close(fig)
    # Read each relevant bulk chunk once and keep native timestamps.
    ledger={}
    for line in (ROOT/"data/processed/bulk_signals_v1/request_results.jsonl").read_text().splitlines():
        r=json.loads(line);ledger[r["request_id"]]=r
    points={}
    for r in ledger.values():
        if r["entity_type"]!="country" or r["datasource"] not in ("bgp","ping-slash24") or not r.get("numeric_samples"):
            continue
        code=str(r["entity_code"])
        if code not in set(d.ioda_entity_code):continue
        key=hashlib.sha256(r["request_url"].encode()).hexdigest()
        path=ROOT/"data/raw/ioda_api/bulk_v1"/(key+".json")
        raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==r["raw_sha256"]
        for group in json.loads(raw)["data"]:
            for item in group:
                if item["entityType"]=="country" and item["datasource"]==r["datasource"] and str(item["entityCode"])==code:
                    store=points.setdefault((code,r["datasource"]),{})
                    for k,v in enumerate(item["values"]):
                        t=item["from"]+k*item["step"]
                        if r["request_from"]<=t<r["request_until"]:store[t]=v
    arrays={}
    for key,series in points.items():
        stamps=np.array(sorted(series))
        values=np.array([np.nan if series[t] is None else series[t] for t in stamps],dtype=float)
        arrays[key]=(stamps,values)
    curves=[];baseline_info=[]
    grid=np.arange(-120,361,10)
    for e in d.itertuples():
        start=pd.Timestamp(e.start_utc).timestamp()
        end=pd.Timestamp(e.end_utc).timestamp()
        for signal,step,pre in [("bgp",300,86400),("ping-slash24",600,604800)]:
            stamps,values=arrays.get((e.ioda_entity_code,signal),(np.array([]),np.array([])))
            left,right=np.searchsorted(stamps,[start-pre,start])
            before=values[left:right]
            before=before[np.isfinite(before)]
            base=np.median(before) if len(before) else np.nan
            cov=len(before)/(pre/step)
            good=np.isfinite(base) and base>0 and cov>=.8
            baseline_info.append(dict(event_id=e.event_id,signal=signal,baseline=base,coverage=cov,usable=good))
            for minute in grid:
                left,right=np.searchsorted(stamps,[start+minute*60,start+(minute+10)*60])
                vals=values[left:right]
                vals=vals[np.isfinite(vals)]
                value=np.median(vals)/base*100 if good and len(vals)==600//step else np.nan
                curves.append(dict(event_id=e.event_id,signal=signal,minute=int(minute),normalized=value))
    curves=pd.DataFrame(curves)
    save("aligned_signal_measurements.csv",curves)
    save("trace_baseline_coverage.csv",pd.DataFrame(baseline_info))
    aggregate=[]
    for cause in TARGETS:
        mask=masks["complete","signal",cause]
        groups={"confirmed_target":d.loc[d.confirmed_cause.eq(cause),"event_id"],
                "all_branch_members":d.loc[mask,"event_id"],"outside_branch":d.loc[~mask,"event_id"]}
        for name,ids in groups.items():
            for (signal,minute),g in curves[curves.event_id.isin(ids)].groupby(["signal","minute"]):
                aggregate.append(dict(cause=cause,group=name,signal=signal,minute=minute,
                    median=g.normalized.median(),q25=g.normalized.quantile(.25),q75=g.normalized.quantile(.75),
                    n=g.normalized.notna().sum(),eligible=len(ids)))
    aggregate=pd.DataFrame(aggregate);save("aggregate_traces.csv",aggregate)
    fig,axes=plt.subplots(4,2,figsize=(13,12),layout="constrained")
    for col,cause in enumerate(TARGETS):
        for row,name in enumerate(["confirmed_target","all_branch_members","outside_branch"]):
            for signal,g in aggregate[aggregate.cause.eq(cause)&aggregate.group.eq(name)].groupby("signal"):
                color="#2a78d6" if signal=="bgp" else "#e47b25"
                axes[row,col].plot(g.minute,g["median"],color=color,label="BGP" if signal=="bgp" else "Active Probing")
                axes[row,col].fill_between(g.minute,g.q25,g.q75,color=color,alpha=.15)
                axes[3,col].plot(g.minute,g.n,label=name+"/"+signal)
            axes[row,col].axvline(0,color="gray",ls="--")
            axes[row,col].set_ylim(0,130);axes[row,col].set_title(cause+"/"+name)
            if col==0:axes[row,col].set_ylabel("Signal (% of baseline)")
            axes[row,col].legend(fontsize=7)
        axes[3,col].set_title("Available observations per ten-minute bin")
        axes[3,col].set_xlabel("Minutes from documented onset")
        axes[3,col].legend(fontsize=6)
    fig.savefig(FIG/"aggregate_signal_traces.png",dpi=140);plt.close(fig)
    representatives=[]
    fig,axes=plt.subplots(4,2,figsize=(13,12),layout="constrained")
    for col,cause in enumerate(TARGETS):
        candidates=d[d.confirmed_cause.eq(cause)].sort_values(["country_code","day"])
        chosen=candidates.drop_duplicates("country_code").drop_duplicates("day").head(4)
        if len(chosen)<4:
            chosen=pd.concat([chosen,candidates[~candidates.event_id.isin(chosen.event_id)].
                loc[lambda q:~q.day.isin(chosen.day)].drop_duplicates("day").head(4-len(chosen))])
        for row,e in enumerate(chosen.itertuples()):
            representatives.append(dict(cause=cause,event_id=e.event_id,country=e.country_code,day=e.day))
            for signal,g in curves[curves.event_id.eq(e.event_id)].groupby("signal"):
                axes[row,col].plot(g.minute,g.normalized,label="BGP" if signal=="bgp" else "Active Probing")
            length=(pd.Timestamp(e.end_utc)-pd.Timestamp(e.start_utc)).total_seconds()/60
            axes[row,col].axvspan(0,length,color="gray",alpha=.15)
            axes[row,col].axvline(0,color="gray",ls="--",lw=.8)
            axes[row,col].axvline(length,color="gray",ls="--",lw=.8)
            axes[row,col].set_xlim(-120,360);axes[row,col].set_ylim(0,130)
            axes[row,col].set_title(cause+" / "+e.country_code+" / "+e.day)
            axes[row,col].legend(fontsize=7)
            if col==0:axes[row,col].set_ylabel("Signal (% of baseline)")
            if row==3:axes[row,col].set_xlabel("Minutes from documented onset")
    fig.savefig(FIG/"diverse_representative_traces.png",dpi=140);plt.close(fig)
    save("trace_representatives.csv",pd.DataFrame(representatives))
    return pd.DataFrame(rows)


def metrics(g):
    k=g[g.truth.ne("")].copy()
    truth=k.truth.to_numpy()
    pred=k.predicted.replace("","abstain").to_numpy()
    p,r,f,s=precision_recall_fscore_support(truth,pred,labels=CAUSES,zero_division=0)
    correct=truth==pred
    supported=pred!="abstain"
    result=dict(n=len(k),countries=k.country.nunique(),accuracy=correct.mean(),
        selective_accuracy=correct[supported].mean() if supported.any() else np.nan,
        balanced_accuracy=r.mean(),macro_precision=p.mean(),macro_recall=r.mean(),macro_f1=f.mean(),
        coverage=supported.mean(),abstention_rate=1-supported.mean(),
        country_weighted_accuracy=pd.Series(correct,index=k.index).groupby(k.country).mean().mean())
    per=pd.DataFrame(dict(cause=CAUSES,precision=p,recall=r,f1=f,support=s))
    per["countries"]=[k.loc[k.truth.eq(c),"country"].nunique() for c in CAUSES]
    cm=pd.DataFrame(confusion_matrix(truth,pred,labels=CAUSES+["abstain"]),
                    index=CAUSES+["abstain"],columns=CAUSES+["abstain"])
    return result,per,cm

def bootstrap(g,other=None):
    g=g[g.truth.ne("")].reset_index(drop=True)
    rng=np.random.default_rng(99)
    correct=g.truth.eq(g.predicted).to_numpy().astype(float)
    baseline=g.truth.eq(g.baseline).to_numpy().astype(float)
    if other is not None:
        baseline=g.event_id.map(other.set_index("event_id").truth.eq(other.set_index("event_id").predicted)).to_numpy(dtype=float)
    countries=g.country.unique()
    values=[]
    for _ in range(500):
        idx=np.concatenate([np.flatnonzero(g.country.eq(c)) for c in rng.choice(countries,len(countries),replace=True)])
        values.append((correct[idx]-baseline[idx]).mean())
    lo,hi=np.quantile(values,[.025,.975])
    return dict(delta_accuracy=(correct-baseline).mean(),delta_ci_low=lo,delta_ci_high=hi)

def evaluate():
    rows=[]; details=[]; predictions=[]
    fixed=prior.read("model_summary.csv").query("role=='eight'")
    for algorithm in ALGORITHMS:
        for config in ("signal","temporal","combined"):
            g=folds(config,algorithm)
            predictions.append(g)
            score,per,cm=metrics(g)
            row=fixed[fixed.algorithm.eq(algorithm)&fixed.configuration.eq(config)].iloc[0]
            internal={c:row[c] for c in ["silhouette","beta_cv","stability","cause_ami","cause_ari","shutdown_ami"]}
            rows.append(dict(algorithm=algorithm,configuration=config,**internal,**score,**bootstrap(g)))
            details.append(per.assign(algorithm=algorithm,configuration=config))
            cm.to_csv(OUT/f"confusion_{algorithm}_{config}.csv")
    allp=pd.concat(predictions,ignore_index=True)
    save("heldout_predictions.csv",allp)
    country_scores=[]
    for (algorithm,config,country),g in allp[allp.truth.ne("")].groupby(["algorithm","configuration","country"]):
        country_scores.append(dict(algorithm=algorithm,configuration=config,country=country,
            n=len(g),accuracy=g.truth.eq(g.predicted).mean(),causes=",".join(sorted(g.truth.unique()))))
    save("country_specific_performance.csv",pd.DataFrame(country_scores))
    save("evaluation.csv",pd.DataFrame(rows))
    save("per_cause_metrics.csv",pd.concat(details,ignore_index=True))
    baseline=allp.query("algorithm=='ward' and configuration=='signal'").copy()
    baseline.predicted=baseline.baseline
    b,per,cm=metrics(baseline)
    save("majority_baseline.csv",pd.DataFrame([b]))
    pairs=[]
    for algorithm in ALGORITHMS:
        for left,right in [("temporal","signal"),("combined","temporal")]:
            a=allp[allp.algorithm.eq(algorithm)&allp.configuration.eq(left)]
            b=allp[allp.algorithm.eq(algorithm)&allp.configuration.eq(right)]
            pairs.append(dict(algorithm=algorithm,comparison=left+" minus "+right,**bootstrap(a,b)))
    save("feature_performance_differences.csv",pd.DataFrame(pairs))
    per=pd.concat(details)
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout="constrained")
    result=pd.DataFrame(rows)
    names=result.algorithm+"/"+result.configuration
    axes[0].barh(names,result.accuracy,label="Accuracy")
    axes[0].barh(names,result.balanced_accuracy,height=.35,label="Balanced accuracy")
    axes[0].legend()
    image=axes[1].imshow(result[["accuracy","balanced_accuracy","macro_f1","coverage"]],vmin=0,vmax=1,cmap="Blues")
    axes[1].set_yticks(range(9),names)
    axes[1].set_xticks(range(4),["Accuracy","Balanced","Macro F1","Coverage"],rotation=25)
    fig.colorbar(image,ax=axes[1])
    fig.savefig(FIG/"heldout_comparison.png",dpi=140);plt.close(fig)
    fig,axes=plt.subplots(3,3,figsize=(14,10),layout="constrained")
    for i,a in enumerate(ALGORITHMS):
        for j,c in enumerate(["signal","temporal","combined"]):
            g=per[(per.algorithm==a)&(per.configuration==c)]
            x=np.arange(6)
            axes[i,j].bar(x-.18,g.precision,.35,label="Precision")
            axes[i,j].bar(x+.18,g.recall,.35,label="Recall")
            axes[i,j].set_xticks(x,g.cause,rotation=65,fontsize=7)
            axes[i,j].set_ylim(0,1);axes[i,j].set_title(a+"/"+c)
    axes[0,0].legend();fig.savefig(FIG/"per_cause_performance.png",dpi=140);plt.close(fig)
    return result

def ablation():
    d=data();rows=[]
    preservation=[]
    for algorithm in ["ward","complete"]:
        for config in ["signal","duration","start_hour","recurrence","combined"]:
            x=matrix(d,config)
            y=cut_tree(linkage(x,method=algorithm),n_clusters=8).ravel()
            _,branches=branch_mapping(d,y)
            for cause,cluster in branches.items():
                mask=y==cluster if cluster is not None else np.zeros(len(d),bool)
                preservation.append(dict(algorithm=algorithm,configuration=config,cause=cause,
                    cluster=cluster,total=int(mask.sum()),confirmed=int((mask&d.confirmed_cause.ne("")).sum()),
                    hits=int((mask&d.confirmed_cause.eq(cause)).sum())))
            stability=[]
            for idx in prior.subsamples(len(d)):
                z=cut_tree(linkage(matrix(d.iloc[idx],config),method=algorithm),n_clusters=8).ravel()
                stability.append(adjusted_rand_score(y[idx],z))
            g=folds(config,algorithm)
            score,_,_=metrics(g)
            rows.append(dict(algorithm=algorithm,configuration=config,**prior.internal(x,y),
                **prior.external(d,y),stability=np.mean(stability),**score,**bootstrap(g)))
    result=pd.DataFrame(rows);save("temporal_ablation.csv",result)
    save("ablation_branch_preservation.csv",pd.DataFrame(preservation))
    fig,axes=plt.subplots(1,2,figsize=(12,4),layout="constrained")
    for algorithm,g in result.groupby("algorithm"):
        axes[0].plot(g.configuration,g.accuracy,marker="o",label=algorithm)
        axes[1].plot(g.configuration,g.cause_ami,marker="o",label=algorithm)
    axes[0].set_title("Held-out accuracy");axes[1].set_title("Descriptive cause AMI")
    for ax in axes:ax.legend();ax.tick_params(axis="x",rotation=25)
    fig.savefig(FIG/"temporal_ablation.png",dpi=140);plt.close(fig)
    return result

def full_memberships():
    d=data();_,assignments=prior.all_results()
    fixed=prior.read("model_summary.csv").query("role=='eight'")
    masks={};rows=[]
    for r in fixed.itertuples():
        y=prior.membership(assignments,r,d)
        # Select matching branches using explicit training-style evidence thresholds.
        _,branches=branch_mapping(d,y)
        for cause in TARGETS:
            mask=y==branches[cause] if branches[cause] is not None else np.zeros(len(d),bool)
            masks[r.algorithm,r.configuration,cause]=mask
            known=d[mask & d.confirmed_cause.ne("")]
            rows.append(dict(algorithm=r.algorithm,configuration=r.configuration,cause=cause,
                cluster=branches[cause],total=int(mask.sum()),confirmed=len(known),
                hits=int(known.confirmed_cause.eq(cause).sum()),countries=d.loc[mask,"country_code"].nunique()))
    return masks,pd.DataFrame(rows)

def memberships():
    d=data();masks,full_branches=full_memberships();save("branch_definitions.csv",full_branches)
    pair=[];patterns=[];composition=[]
    for config in ("signal","temporal","combined"):
        for cause in TARGETS:
            votes=np.column_stack([masks[a,config,cause] for a in ALGORITHMS])
            for a,b in combinations(range(3),2):
                x,y=votes[:,a],votes[:,b]
                pair.append(dict(configuration=config,cause=cause,left=ALGORITHMS[a],right=ALGORITHMS[b],
                    intersection=int((x&y).sum()),union=int((x|y).sum()),
                    jaccard=(x&y).sum()/(x|y).sum() if (x|y).any() else np.nan))
            for i,e in enumerate(d.itertuples()):
                patterns.append(dict(configuration=config,cause=cause,event_id=e.event_id,
                    country=e.country_code,truth=e.confirmed_cause,votes=int(votes[i].sum()),
                    ward=bool(votes[i,0]),complete=bool(votes[i,1]),gmm=bool(votes[i,2])))
            for n in (1,2,3):
                g=d[votes.sum(axis=1)==n]
                for label,count in g.confirmed_cause.replace("","unknown").value_counts().items():
                    composition.append(dict(configuration=config,cause=cause,exact_algorithms=n,
                                            label=label,observations=count))
    save("membership_overlap.csv",pd.DataFrame(pair))
    save("membership_patterns.csv",pd.DataFrame(patterns))
    save("shared_membership_causes.csv",pd.DataFrame(composition))
    # Predeclared complete-linkage cuts: describe actual branch memberships and cause overlap.
    comparisons=[]
    x=matrix(d,"signal");tree=linkage(x,method="complete")
    reference=cut_tree(tree,n_clusters=8).ravel()
    _,refbranches=branch_mapping(d,reference)
    for k in (5,8,14):
        y=cut_tree(tree,n_clusters=k).ravel()
        _,branches=branch_mapping(d,y)
        for cause in TARGETS:
            a=reference==refbranches[cause] if refbranches[cause] is not None else np.zeros(len(d),bool)
            b=y==branches[cause] if branches[cause] is not None else np.zeros(len(d),bool)
            comparisons.append(dict(k=k,cause=cause,total=int(b.sum()),confirmed=int((b&d.confirmed_cause.ne("")).sum()),
                hits=int((b&d.confirmed_cause.eq(cause)).sum()),intersection=int((a&b).sum()),
                union=int((a|b).sum()),jaccard=(a&b).sum()/(a|b).sum() if (a|b).any() else np.nan))
    save("neighboring_cuts.csv",pd.DataFrame(comparisons))
    from scipy.cluster.hierarchy import to_tree
    fig,axes=plt.subplots(3,1,figsize=(13,9),layout="constrained")
    _,nodes=to_tree(tree,rd=True)
    for ax,k in zip(axes,(5,8,14)):
        labels=cut_tree(tree,n_clusters=k).ravel()
        _,target_branches=branch_mapping(d,labels)
        def leaf_label(leaf):
            node=nodes[leaf]
            c=int(np.unique(labels[node.pre_order()])[0])
            targets=[cause for cause,value in target_branches.items() if value==c]
            return f"C{c} / {node.count}"+("\n"+",".join(targets) if targets else "")
        height=(tree[-k,2]+tree[-k+1,2])/2
        dendrogram(tree,truncate_mode="lastp",p=k,leaf_label_func=leaf_label,color_threshold=height,ax=ax)
        ax.axhline(height,color="gray",ls="--")
        ax.set_title(f"Complete signal tree: {k} clusters")
        ax.set_ylabel("Linkage distance")
    fig.suptitle("Leaves: cluster ID / observations; cause names indicate candidate associations",fontsize=11)
    fig.savefig(FIG/"signature_dendrograms.png",dpi=140);plt.close(fig)
    labels=[];values=[];profiles=[]
    standard=matrix(d,"signal")
    for r in full_branches.itertuples():
        mask=masks[r.algorithm,r.configuration,r.cause]
        labels.append(r.algorithm+"/"+r.configuration+"/"+r.cause)
        values.append([r.hits,r.confirmed-r.hits,r.total-r.confirmed])
        profiles.append(standard[mask].mean(axis=0) if mask.any() else np.full(7,np.nan))
    fig,axes=plt.subplots(1,2,figsize=(15,9),layout="constrained")
    values=np.array(values)
    left=np.zeros(len(labels))
    for i,name in enumerate(["Target confirmed","Other confirmed","Unknown"]):
        axes[0].barh(labels,values[:,i],left=left,label=name);left+=values[:,i]
    axes[0].legend(fontsize=7);axes[0].set_title("Cause composition with unknown members")
    im=axes[1].imshow(profiles,cmap="coolwarm",vmin=-2,vmax=2,aspect="auto")
    axes[1].set_xticks(range(7),prior.SIGNAL,rotation=80,fontsize=7)
    axes[1].set_yticks(range(len(labels)),labels,fontsize=7)
    axes[1].set_title("Branch means in standardized signal space")
    fig.colorbar(im,ax=axes[1])
    fig.savefig(FIG/"branch_profiles_and_unknowns.png",dpi=140);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,5),layout="constrained")
    tab=pd.DataFrame(pair)
    ax.barh(tab.configuration+"/"+tab.cause+"/"+tab.left+"-"+tab.right,tab.jaccard)
    ax.set_xlabel("Jaccard of actual observation membership")
    fig.savefig(FIG/"membership_overlap.png",dpi=140);plt.close(fig)
    return tab

def selective_metrics(g,cause,n):
    vote=g.votes.ge(n)
    truth=g.truth
    known=truth.ne("")
    hits=int((vote&truth.eq(cause)).sum())
    confirmed=int((vote&known).sum())
    precision=hits/confirmed if confirmed else np.nan
    recall=hits/int(truth.eq(cause).sum()) if truth.eq(cause).any() else np.nan
    f1=2*precision*recall/(precision+recall) if precision+recall>0 else 0.
    return dict(cause=cause,threshold=n,total=len(g),flagged=int(vote.sum()),confirmed=confirmed,
        unknown=int((vote&~known).sum()),precision=precision,recall=recall,f1=f1,
        coverage=vote.mean(),abstention=1-vote.mean(),countries=g.loc[vote,"country"].nunique(),
        confirmed_label_coverage=confirmed/int(vote.sum()) if vote.any() else np.nan,
        confirmed_flagged_countries=g.loc[vote&known,"country"].nunique(),
        target_hit_countries=g.loc[vote&truth.eq(cause),"country"].nunique(),
        country_weighted_precision=g.loc[vote&known].assign(correct=lambda q:q.truth.eq(cause)).
            groupby("country").correct.mean().mean())

def selective():
    descriptive=read("membership_patterns.csv")
    predictions=read("heldout_predictions.csv")
    # Hard conflict policy: if both exam and cable thresholds pass, abstain on both.
    rows=[];all_candidates=[];confidence_rows=[]
    for phase in ["descriptive","heldout"]:
        for config in ("signal","temporal","combined"):
            if phase=="descriptive":
                p=descriptive[descriptive.configuration.eq(config)].pivot(
                    index="event_id",columns="cause",values="votes")
                meta=data().set_index("event_id")
                base=pd.DataFrame(dict(country=meta.country_code,truth=meta.confirmed_cause)).loc[p.index]
            else:
                g=predictions[predictions.configuration.eq(config)]
                p=g.groupby("event_id")[["exams_vote","cable_vote"]].sum().rename(
                    columns={"exams_vote":"exams","cable_vote":"cable-cut"})
                base=g.drop_duplicates("event_id").set_index("event_id")[["country","truth"]].loc[p.index]
            for n in (1,2,3):
                conflict=p.exams.ge(n)&p["cable-cut"].ge(n)
                for cause in TARGETS:
                    part=base.copy();part["votes"]=p[cause].where(~conflict,0)
                    result=selective_metrics(part,cause,n)
                    labeled=part[part.truth.ne("")]
                    boot=[];rng=np.random.default_rng(83)
                    countries=labeled.country.unique()
                    country_indices={c:np.flatnonzero(labeled.country.eq(c)) for c in countries}
                    flagged=labeled.votes.ge(n).to_numpy()
                    correct=labeled.truth.eq(cause).to_numpy()
                    for _ in range(300):
                        idx=np.concatenate([country_indices[c] for c in rng.choice(countries,len(countries),replace=True)])
                        denominator=flagged[idx].sum()
                        if denominator:boot.append((flagged[idx]&correct[idx]).sum()/denominator)
                    result.update(phase=phase,configuration=config,method="agreement",conflicts=int(conflict.sum()),
                        precision_ci_low=np.quantile(boot,.025) if boot else np.nan,
                        precision_ci_high=np.quantile(boot,.975) if boot else np.nan)
                    rows.append(result)
                    if phase=="descriptive":
                        ids=part.index[part.votes.ge(n)&part.truth.eq("")]
                        extra=data().set_index("event_id").loc[ids].copy()
                        extra["candidate_signature"]=cause;extra["agreement_threshold"]=n
                        extra["agreement_votes"]=part.loc[ids,"votes"];extra["configuration"]=config
                        all_candidates.append(extra.reset_index())
    for phase in ("descriptive","heldout"):
        for config in ("signal","temporal","combined"):
            for algorithm in ALGORITHMS:
                for cause in TARGETS:
                    if phase=="descriptive":
                        part=descriptive[descriptive.configuration.eq(config)&descriptive.cause.eq(cause)].copy()
                        part["votes"]=part[algorithm].astype(int)
                    else:
                        part=predictions[predictions.configuration.eq(config)&predictions.algorithm.eq(algorithm)].copy()
                        part["votes"]=part["exams_vote" if cause=="exams" else "cable_vote"].astype(int)
                    r=selective_metrics(part,cause,1)
                    rows.append(dict(r,phase=phase,configuration=config,method=algorithm,conflicts=0,
                                     precision_ci_low=np.nan,precision_ci_high=np.nan))
    result=pd.DataFrame(rows);save("selective_metrics.csv",result)
    save("unlabeled_candidates_for_future_review.csv",pd.concat(all_candidates,ignore_index=True))
    # Supplementary component-confidence check without equating confidence and cause.
    g=predictions[predictions.algorithm.eq("gmm") & predictions.truth.ne("")].copy()
    for config,part in g.groupby("configuration"):
        for threshold in (0.,.8,.95):
            kept=part[pd.to_numeric(part.confidence).ge(threshold)]
            confidence_rows.append(dict(configuration=config,threshold=threshold,
                retained=len(kept),accuracy=kept.truth.eq(kept.predicted).mean() if len(kept) else np.nan))
    save("gmm_confidence_sensitivity.csv",pd.DataFrame(confidence_rows))
    fig,axes=plt.subplots(1,3,figsize=(13,4),layout="constrained")
    for config,g in result[result.phase.eq("heldout")&result.method.eq("agreement")].groupby("configuration"):
        for cause,sub in g.groupby("cause"):
            for ax,m in zip(axes,["precision","recall","coverage"]):
                ax.plot(sub.threshold,sub[m],marker="o",label=config+"/"+cause)
                ax.set_title(m);ax.set_xticks([1,2,3]);ax.set_ylim(0,1.05)
    axes[0].legend(fontsize=6)
    fig.savefig(FIG/"selective_precision_recall_coverage.png",dpi=140);plt.close(fig)
    return result

