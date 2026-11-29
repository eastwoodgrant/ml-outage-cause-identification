"""Independent consistency checks on the saved research artifacts."""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
import nbformat
import final_study as s

def run():
    checks=[]
    def check(name,condition):
        assert condition,name
        checks.append(dict(check=name,passed=True))
    d=s.data();known=d[d.confirmed_cause.ne("")]
    check("cohort unique, finite, fixed",len(d)==d.event_id.nunique()==512 and
        np.isfinite(d[s.CONFIGS["combined"]].to_numpy(float)).all())
    check("confirmed labels and Namibia preserved",len(known)==71 and known.country_code.nunique()==30
        and "NA" in set(known.country_code) and set(known.confirmed_cause)==set(s.CAUSES))
    manifest=json.loads((s.OUT/"manifest.json").read_text())
    for group in ("input_hashes","reference_hashes"):
        for path,h in manifest[group].items():check("unchanged "+path,hashlib.sha256((s.ROOT/path).read_bytes()).hexdigest()==h)
    ev=s.read("evaluation.csv");p=s.read("heldout_predictions.csv");per=s.read("per_cause_metrics.csv")
    check("nine comparable configurations",len(ev)==9 and len(p)==9*283 and not p.duplicated(["algorithm","configuration","event_id"]).any())
    for r in ev.itertuples():
        g=p[p.algorithm.eq(r.algorithm)&p.configuration.eq(r.configuration)]
        k=g[g.truth.ne("")]
        cm=pd.read_csv(s.OUT/f"confusion_{r.algorithm}_{r.configuration}.csv",index_col=0)
        check(f"confusion denominator {r.algorithm}/{r.configuration}",int(cm.to_numpy().sum())==len(k)==71 and
            np.isclose(np.trace(cm.to_numpy())/71,r.accuracy) and
            np.isclose(k.predicted.ne("abstain").mean(),r.coverage))
        detail=per[per.algorithm.eq(r.algorithm)&per.configuration.eq(r.configuration)]
        check(f"cause support {r.algorithm}/{r.configuration}",detail.support.sum()==71 and
            np.isclose(detail.recall.mean(),r.balanced_accuracy))
    decisions=s.read("selective_observation_decisions.csv")
    sel=s.read("selective_metrics.csv").query("method=='agreement'")
    check("36 prespecified selective comparisons",len(sel)==36)
    for r in sel.itertuples():
        g=decisions[decisions.phase.eq(r.phase)&decisions.configuration.eq(r.configuration)&
            decisions.cause.eq(r.cause)&decisions.threshold.eq(r.threshold)]
        flags=g[g.flagged];labeled=flags[flags.truth.ne("")]
        hits=labeled.truth.eq(r.cause).sum();target=g.truth.eq(r.cause).sum()
        check(f"selective counts {r.phase}/{r.configuration}/{r.cause}/{r.threshold}",len(g)==r.total and
            len(flags)==r.flagged and len(labeled)==r.confirmed and len(flags)-len(labeled)==r.unknown and
            not flags.conflict.any() and np.isclose(hits/target,r.recall))
        if len(labeled):check(f"selective precision {r.phase}/{r.configuration}/{r.cause}/{r.threshold}",np.isclose(hits/len(labeled),float(r.precision)))
        else:check(f"undefined precision {r.phase}/{r.configuration}/{r.cause}/{r.threshold}",r.precision=="")
    candidates=s.read("unlabeled_candidates_for_future_review.csv")
    check("candidate labels remain unknown",candidates.confirmed_cause.eq("").all() and
        set(candidates.event_id).issubset(set(d.loc[d.confirmed_cause.eq(""),"event_id"])))
    profiles=s.read("cluster_characterization.csv")
    totals=profiles.groupby(["algorithm","configuration"])[["total","confirmed","unknown"]].sum()
    check("all-cluster accounting",len(profiles)==72 and len(totals)==9 and
        totals.total.eq(512).all() and totals.confirmed.eq(71).all() and totals.unknown.eq(441).all())
    patterns=s.read("membership_patterns.csv")
    for r in s.read("membership_overlap.csv").itertuples():
        g=patterns[patterns.configuration.eq(r.configuration)&patterns.cause.eq(r.cause)]
        a,b=g[r.left],g[r.right]
        check(f"exact membership overlap {r.configuration}/{r.cause}/{r.left}/{r.right}",
            (a&b).sum()==r.intersection and (a|b).sum()==r.union)
    curves=s.read("aligned_signal_measurements.csv")
    check("complete elapsed-time grid",len(curves)==512*2*49 and not curves.duplicated(["event_id","signal","minute"]).any())
    reps=s.read("trace_representatives.csv")
    check("diverse representative dates",len(reps)==8 and reps.groupby("cause").day.nunique().eq(4).all())
    for name,h in manifest["final_code_hashes"].items():
        check("code hash "+name,hashlib.sha256((Path(s.__file__).parent/name).read_bytes()).hexdigest()==h)
    notebooks=sorted(Path(s.__file__).parent.glob("*.ipynb"));check("seven notebooks",len(notebooks)==7)
    for path in notebooks:
        b=nbformat.read(path,as_version=4);nbformat.validate(b)
        codes=[c for c in b.cells if c.cell_type=="code"]
        check("executed "+path.name,all(c.execution_count is not None for c in codes) and
            not any(o.output_type=="error" for c in codes for o in c.outputs))
    report=(s.OUT/"FINAL_CLUSTERING_EVALUATION_SUMMARY.md").read_text(encoding="utf8")
    check("report sections A through M",all("## "+letter+". " in report for letter in "ABCDEFGHIJKLM"))
    s.save("verification_checks.csv",pd.DataFrame(checks));print(f"Passed {len(checks)} saved-artifact checks")
    return pd.DataFrame(checks)

if __name__=="__main__":run()
