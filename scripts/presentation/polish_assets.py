"""Render the explicitly conceptual partial-overlap feature teaching example.

No research data, simulated outcomes, API calls or model fits are involved.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT/'results/figures/final_presentation_updated/polish_2026_11_29'
OUT.mkdir(parents=True,exist_ok=True)
BLUE='#2A78D6';ORANGE='#EB6834';PURPLE='#7963AD';GRAY='#B8BBC0';INK='#181818'
plt.rcParams.update({'font.family':'Arial','font.size':16,'axes.labelsize':16,
    'xtick.labelsize':15,'ytick.labelsize':15,'axes.spines.top':False,'axes.spines.right':False,
    'figure.facecolor':'white','savefig.facecolor':'white'})

bins=np.arange(0,120,10)
joint=np.ones(12,dtype=bool)
bgp_depressed=(bins>=0)&(bins<80)
ap_depressed=(bins>=30)&(bins<120)
both=joint&bgp_depressed&ap_depressed
either=joint&(bgp_depressed|ap_depressed)
ratio=float(both.sum()/either.sum())
assert (bgp_depressed.sum(),ap_depressed.sum(),both.sum(),either.sum())==(8,9,5,12)

fig,(ax,runs)=plt.subplots(2,1,figsize=(12.2,3.65),sharex=True,
    gridspec_kw={'height_ratios':[1.8,1.25],'hspace':.07},layout='constrained')
ax.plot([-20,0,0,20,20,50,50,80,80,150],[100,100,55,55,40,40,55,55,100,100],
    c=BLUE,lw=2.8,label='BGP')
ax.plot([-20,30,30,60,60,90,90,120,120,150],[100,100,35,35,25,25,35,35,100,100],
    c=ORANGE,lw=2.8,label='Active Probing')
ax.axhline(100,c='gray',ls='--',lw=.9);ax.axhline(80,c='gray',ls=':',lw=.9)
ax.set_yticks([80,100],['80% threshold','Baseline'])
ax.set_ylim(0,142);ax.set_xlim(-20,150)
ax.legend(loc='upper right',ncol=2,fontsize=15,frameon=False)
ax.annotate('Typical relative drop',xy=(9,55),xytext=(-18,121),fontsize=16,
    arrowprops=dict(arrowstyle='->',color=INK),va='center')
ax.annotate('Deepest 30-min loss',xy=(74,25),xytext=(96,8),fontsize=16,
    arrowprops=dict(arrowstyle='->',color=INK),va='center',ha='left')
ax.tick_params(axis='x',which='both',bottom=False,labelbottom=False)
ax.spines['bottom'].set_visible(False)

for y,left,width,color,label in [(2,0,80,BLUE,'8 bins / 80 min'),(1,30,90,ORANGE,'9 bins / 90 min')]:
    runs.barh(y,width,left=left,height=.64,color=color)
    runs.text(left+width/2,y,label,va='center',ha='center',fontsize=15,color='white',weight='bold')
runs.barh(0,120,left=0,height=.64,color=GRAY)
runs.barh(0,50,left=30,height=.64,color=PURPLE)
runs.text(55,0,'Both: 5 bins',ha='center',va='center',color='white',weight='bold',fontsize=15)
runs.text(101,0,'Union: 12',ha='center',va='center',fontsize=15)
runs.set_yticks([2,1,0],['BGP run','AP run','Either / both'])
runs.set_ylim(-.55,2.55)
runs.set_xticks([0,30,80,120]);runs.set_xticks(np.arange(0,121,10),minor=True)
runs.set_axisbelow(True);runs.grid(axis='x',which='minor',color='#eeeeee',lw=.7)
runs.set_xlabel('Conceptual minutes (10-min bins): overlap = 5 / 12 = 0.417',fontsize=16)
runs.spines['left'].set_visible(False);runs.tick_params(axis='y',length=0)
name='partial_overlap_features.png'
fig.savefig(OUT/name,dpi=180,bbox_inches='tight');plt.close(fig)
example=dict(kind='Conceptual illustration; not an observed outage',joint_bin_start_minutes=bins.tolist(),
    joint_observed=joint.tolist(),bgp_depressed=bgp_depressed.tolist(),ap_depressed=ap_depressed.tolist(),
    bgp_interval_minutes=[0,80],ap_interval_minutes=[30,120],bgp_run_minutes=80,ap_run_minutes=90,
    intersection_bins=int(both.sum()),union_bins=int(either.sum()),overlap=ratio,
    displayed_overlap=f'{ratio:.3f}',threshold_percent_baseline=80,deepest_window_minutes=30,
    source='docs/outage-feature-dataset.md: definition; teaching values are conceptual',
    image=name,sha256=hashlib.sha256((OUT/name).read_bytes()).hexdigest())
(OUT/'conceptual_overlap_example.json').write_text(json.dumps(example,indent=2),encoding='utf8')
(OUT/'figure_registry.json').write_text(json.dumps([dict(file=name,source=example['source'],kind=example['kind'],sha256=example['sha256'])],indent=2),encoding='utf8')
print('Rendered conceptual partial overlap: 5/12 =',f'{ratio:.3f}','with unequal 80/90-minute runs.')
