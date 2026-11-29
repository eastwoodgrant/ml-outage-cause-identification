"""Additional characterization and denominator checks; no additional model fits."""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import final_study as s

def run():
    d=s.data(); known=d[d.confirmed_cause.ne("")]
    country_counts=known.groupby(["country_code","confirmed_cause"]).size().rename("observations").reset_index()
    s.save("confirmed_cause_country_counts.csv",country_counts)
    s.save("cohort_audit_details.csv",pd.DataFrame([
        dict(item="rows",value=len(d)),dict(item="countries",value=d.country_code.nunique()),
        dict(item="start_min_utc",value=d.start_utc.min()),dict(item="start_max_utc",value=d.start_utc.max()),
        dict(item="confirmed",value=len(known)),dict(item="confirmed_countries",value=known.country_code.nunique()),
        dict(item="unknown",value=d.confirmed_cause.eq("").sum()),
        dict(item="country_day_proxies",value=d.country_day_proxy.nunique())]))
    # All eight clusters in each original configuration, including unknown members.
    _,assignments=s.prior.all_results()
    models=s.prior.read("model_summary.csv").query("role=='eight'")
    rows=[];features=s.prior.SIGNAL+["duration_h","local_start_hour","recurrence_24h"]
    fig,axes=plt.subplots(3,3,figsize=(16,11),layout="constrained")
    for model in models.itertuples():
        y=s.prior.membership(assignments,model,d)
        z=s.matrix(d,model.configuration)
        means=[]
        for cluster in sorted(set(y)):
            g=d[y==cluster];k=g[g.confirmed_cause.ne("")]
            row=dict(algorithm=model.algorithm,configuration=model.configuration,cluster=int(cluster),
                total=len(g),confirmed=len(k),unknown=len(g)-len(k),label_coverage=len(k)/len(g),
                countries=g.country_code.nunique(),country_days=g.country_day_proxy.nunique(),
                country_counts=json.dumps(g.country_code.value_counts().to_dict(),sort_keys=True),
                cause_counts=json.dumps(k.confirmed_cause.value_counts().to_dict(),sort_keys=True))
            for f in features:
                row.update({f+"_median":g[f].median(),f+"_q25":g[f].quantile(.25),f+"_q75":g[f].quantile(.75)})
            means.append(z[y==cluster].mean(axis=0))
            for j,f in enumerate(s.CONFIGS[model.configuration]):row[f+"_standardized_mean"]=means[-1][j]
            rows.append(row)
        ax=axes[s.ALGORITHMS.index(model.algorithm),["signal","temporal","combined"].index(model.configuration)]
        image=ax.imshow(means,vmin=-2,vmax=2,cmap="coolwarm",aspect="auto")
        ax.set_title(model.algorithm+" / "+model.configuration+" / k=8")
        ax.set_yticks(range(8),[f"C{i}" for i in range(8)])
        ax.set_xticks(range(len(means[0])),s.CONFIGS[model.configuration],rotation=80,fontsize=6)
    fig.colorbar(image,ax=axes.ravel().tolist(),label="Cluster mean in transformed model space")
    fig.savefig(s.FIG/"all_cluster_profiles.png",dpi=160);plt.close(fig)
    full=pd.DataFrame(rows);s.save("cluster_characterization.csv",full)
    masks,b=s.full_memberships();details=[]
    for r in b.itertuples():
        g=d[masks[r.algorithm,r.configuration,r.cause]]; k=g[g.confirmed_cause.ne("")]
        base=(d.confirmed_cause.eq(r.cause).sum()/len(known))
        purity=r.hits/r.confirmed if r.confirmed else np.nan
        details.append(dict(algorithm=r.algorithm,configuration=r.configuration,cause=r.cause,cluster=r.cluster,
            total=len(g),confirmed=len(k),unknown=len(g)-len(k),label_coverage=len(k)/len(g) if len(g) else np.nan,
            target_hits=r.hits,purity=purity,capture=r.hits/d.confirmed_cause.eq(r.cause).sum(),
            enrichment=purity/base,countries=g.country_code.nunique(),country_days=g.country_day_proxy.nunique(),
            confirmed_countries=k.country_code.nunique(),target_countries=k.loc[k.confirmed_cause.eq(r.cause),"country_code"].nunique(),
            cause_counts=json.dumps(k.confirmed_cause.value_counts().to_dict(),sort_keys=True),
            country_counts=json.dumps(g.country_code.value_counts().to_dict(),sort_keys=True)))
    s.save("branch_characterization.csv",pd.DataFrame(details))
    # Recurrence/overlap is retrospective; document redundant duration dimensions.
    cor=d[["duration_h","bgp_longest_drop_minutes","ap_longest_drop_minutes"]].corr(method="spearman")
    cor.rename_axis("feature").reset_index().to_csv(s.OUT/"duration_spearman_correlations.csv",index=False)
    patterns=s.read("membership_patterns.csv")
    geo=patterns.groupby(["configuration","cause","votes","country","truth"]).size().rename("observations").reset_index()
    s.save("shared_membership_geography.csv",geo)
    # Observation-level selective decisions permit auditing every denominator and conflict.
    pred=s.read("heldout_predictions.csv");decisions=[];candidates=[]
    for phase in ("descriptive","heldout"):
        for config in ("signal","temporal","combined"):
            if phase=="descriptive":
                v=patterns[patterns.configuration.eq(config)].pivot(index="event_id",columns="cause",values="votes")
                meta=d.set_index("event_id").loc[v.index]
                base=pd.DataFrame(dict(country=meta.country_code,truth=meta.confirmed_cause))
            else:
                p=pred[pred.configuration.eq(config)]
                v=p.groupby("event_id")[["exams_vote","cable_vote"]].sum().rename(columns={"exams_vote":"exams","cable_vote":"cable-cut"})
                base=p.drop_duplicates("event_id").set_index("event_id").loc[v.index,["country","truth"]]
            for threshold in (1,2,3):
                conflict=v.exams.ge(threshold)&v["cable-cut"].ge(threshold)
                for cause in s.TARGETS:
                    part=base.copy();part["phase"]=phase;part["configuration"]=config;part["cause"]=cause
                    part["threshold"]=threshold;part["votes"]=v[cause];part["conflict"]=conflict
                    part["flagged"]=v[cause].ge(threshold)&~conflict
                    decisions.append(part.reset_index())
                    if phase=="descriptive":
                        flags=part[part.flagged&part.truth.eq("")]
                        q=d.set_index("event_id").loc[flags.index].copy()
                        q["candidate_signature"]=cause;q["configuration"]=config
                        q["agreement_threshold"]=threshold;q["agreement_votes"]=flags.votes
                        for a in s.ALGORITHMS:
                            pat=patterns[patterns.configuration.eq(config)&patterns.cause.eq(cause)].set_index("event_id")
                            q[a+"_signature_vote"]=pat.loc[q.index,a]
                            row=b[b.algorithm.eq(a)&b.configuration.eq(config)&b.cause.eq(cause)].iloc[0]
                            q[a+"_signature_cluster"]=row.cluster
                        candidates.append(q.reset_index())
    decisions=pd.concat(decisions,ignore_index=True);s.save("selective_observation_decisions.csv",decisions)
    s.save("unlabeled_candidates_for_future_review.csv",pd.concat(candidates,ignore_index=True))
    georows=[]
    for keys,g in decisions.groupby(["phase","configuration","cause","threshold","country"]):
        phase,config,cause,n,country=keys
        score=s.selective_metrics(g.assign(votes=g.flagged.astype(int)),cause,1)
        score.update(phase=phase,configuration=config,threshold=n,country=country)
        georows.append(score)
    s.save("selective_country_performance.csv",pd.DataFrame(georows))
    # Country sensitivity on stored genuine heldout predictions, distinct from refit experiments.
    sensitivity=[]
    for (a,c),g in pred.groupby(["algorithm","configuration"]):
        for variant,excluded in [("all",[]),("exclude_SY",["SY"]),("exclude_IQ",["IQ"]),("exclude_IR_IQ_SY",["IR","IQ","SY"])]:
            kept=g[~g.country.isin(excluded)];score,_,_=s.metrics(kept)
            sensitivity.append(dict(algorithm=a,configuration=c,variant=variant,**score))
    s.save("heldout_country_exclusion_sensitivity.csv",pd.DataFrame(sensitivity))
    fig,axes=plt.subplots(1,2,figsize=(16,7),layout="constrained")
    tab=country_counts.pivot(index="confirmed_cause",columns="country_code",values="observations").fillna(0).reindex(s.CAUSES)
    image=axes[0].imshow(tab,aspect="auto",cmap="Blues")
    axes[0].set_yticks(range(6),tab.index);axes[0].set_xticks(range(len(tab.columns)),tab.columns,rotation=90)
    axes[0].set_title("Confirmed causes: 71 observations / 30 countries")
    for i in range(6):
        for j in range(len(tab.columns)):
            if tab.iloc[i,j]:axes[0].text(j,i,str(int(tab.iloc[i,j])),ha="center",va="center",fontsize=7)
    counts=d.confirmed_cause.replace("","unknown").value_counts()
    axes[1].barh(counts.index,counts);axes[1].set_title("Confirmed cause coverage in all 512 observations")
    for i,count in enumerate(counts):axes[1].text(count,i,str(count),va="center")
    fig.savefig(s.FIG/"confirmed_label_coverage.png",dpi=150);plt.close(fig)
    return pd.DataFrame(details)

def replay_legacy_gmm_fold():
    """Diagnose an old saved-output discrepancy separately from the tied-majority correction."""
    d=s.prior.frame();train=d[d.country_code.ne("IQ")].copy();test=d[d.country_code.eq("IQ")].copy()
    x,_=s.prior.transform(train,"signal");z,_=s.prior.transform(test,"signal",training=train)
    fits=[];diagnostics=[]
    for covariance in s.prior.COVS:
        model,warnings=s.prior.gmm_fit(x,8,covariance)
        y=model.predict(x);_,sizes=np.unique(y,return_counts=True)
        valid=len(sizes)==8 and sizes.min()>=5
        fits.append((not model.converged_,not valid,model.bic(x),model))
        diagnostics.append(dict(country="IQ",configuration="signal",covariance=covariance,
            converged=model.converged_,min_size=int(sizes.min()),valid_size=valid,bic=model.bic(x),
            warnings=json.dumps(warnings)))
    model=min(fits,key=lambda q:q[:3])[-1];train["cluster"]=model.predict(x)
    labeled=train[train.confirmed_cause.fillna("").ne("")]
    legacy=labeled.groupby("cluster").confirmed_cause.agg(lambda q:q.value_counts().index[0])
    test["legacy_code_replay_prediction"]=[legacy.get(c,"") for c in model.predict(z)]
    old=s.prior.read("heldout_cause_assignments.csv").query("algorithm=='gmm' and configuration=='signal'")
    merged=old.merge(test[["event_id","legacy_code_replay_prediction"]],on="event_id",validate="one_to_one")
    current=s.read("heldout_predictions.csv").query("algorithm=='gmm' and configuration=='signal'")
    merged=merged.merge(current[["event_id","predicted"]].rename(columns={"predicted":"final_prediction"}),on="event_id",validate="one_to_one")
    merged["saved_vs_replay_difference"]=merged.predicted.ne(merged.legacy_code_replay_prediction)
    s.save("legacy_gmm_IQ_fold_replay.csv",merged);s.save("legacy_gmm_IQ_fold_diagnostics.csv",pd.DataFrame(diagnostics))
    return merged
