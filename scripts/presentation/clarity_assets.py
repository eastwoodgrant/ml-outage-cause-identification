"""Presentation-only figures from frozen research outputs. No fits or retrieval."""
from pathlib import Path
import hashlib,json,subprocess,sys
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(sys.argv[1]).resolve();out=root/'results/figures/final_presentation_updated/clarity_2026_11_29'
out.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(root/'scripts/presentation/polish_assets.py'),str(root),str(out)],check=True)
registry=json.loads((out/'figure_registry.json').read_text())
plt.rcParams.update({'font.family':'Arial','font.size':17,'axes.labelsize':17,'xtick.labelsize':15,'ytick.labelsize':15,
    'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','savefig.facecolor':'white'})
agg=pd.read_csv(root/'results/final_clustering_evaluation/aggregate_traces.csv',keep_default_na=False)
agg=agg[agg.group.eq('confirmed_target')]
fig,axes=plt.subplots(1,2,figsize=(12.2,3.45),layout='constrained')
for ax,cause in zip(axes,['exams','cable-cut']):
    for signal,color,label in [('bgp','#2A78D6','BGP'),('ping-slash24','#EB6834','Active Probing')]:
        g=agg[agg.cause.eq(cause)&agg.signal.eq(signal)]
        ax.plot(g.minute,g['median'],c=color,lw=2.8,label=label)
        ax.fill_between(g.minute,g.q25,g.q75,color=color,alpha=.18)
    ax.axvline(0,c='gray',ls='--',lw=.9);ax.set_ylim(0,130);ax.set_yticks([0,50,100]);ax.set_xticks([0,180,360]);ax.set_xlabel('Minutes from onset')
axes[0].set_ylabel('Signal (% of baseline)');axes[0].legend(ncol=2,fontsize=14,loc='upper right')
name='confirmed_profiles.png';fig.savefig(out/name,dpi=180,bbox_inches='tight');plt.close(fig)
registry.append(dict(file=name,source='results/final_clustering_evaluation/aggregate_traces.csv',
    kind='Confirmed-cause pointwise medians and IQR; same data and scales as preceding figure',
    sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
(out/'figure_registry.json').write_text(json.dumps(registry,indent=2),encoding='utf8')
print('Prepared two presentation figures; research data and results unchanged.')
