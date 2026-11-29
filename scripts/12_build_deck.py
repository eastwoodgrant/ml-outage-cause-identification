"""Rebuild the editable final deck directly from docs/slides_final_draft.md.

Windows requirements: installed Microsoft PowerPoint, Python and repository assets.
No packages are installed and no modeling is performed. Images come from saved results.
"""
from pathlib import Path
import argparse,sys,subprocess,json,hashlib,re,csv
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/presentation'))
from deck_source import read_slides,plain,bullets

def prepare():
    source=ROOT/'docs/slides_final_draft.md';slides=read_slides(source)
    assert len([s for s in slides if s['number'].isdigit()])==15
    assert sum(s['seconds'] for s in slides if s['number'].isdigit())==830
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    revision=ROOT/'results/figures/final_presentation_updated/clarity_2026_11_29'
    revision.mkdir(parents=True,exist_ok=True)
    layout={'1':'cover','2':'question','3':'dataset','5':'features','6':'method','7':'discovery','8':'signatures','9':'walkthrough','10':'overlap_metrics',
        '11':'heldout','12':'supervised','13':'selective','14':'limitations','15':'conclusion',
        'B2':'table','B12':'text','B13':'text','B17':'selective_thresholds'}
    for i,s in enumerate(slides,1):
        s['index']=i;s['layout']=layout.get(s['number'],'figure')
        s['bullets']=bullets(s)
        for label,key in [('Question','question'),('Takeaway','takeaway'),('Comparison','comparison'),('Next study','next_study')]:
            match=re.search(r'\*\*'+label+r':\*\* (.+)',s['content'])
            s[key]=plain(match[1]) if match else ''
        if s['number']=='13':
            s['method_line']=re.search(r'\*\*Method:\*\* (.+)',s['content'])[1]
        s['caption']=' '.join(re.findall(r'^\*([^*\n].*?)\*$',s['visual'],re.M))
        s['caption']=plain(s['caption'])
        explicit=re.search(r'\*\*On-slide caption:\*\* (.+)',s['visual'])
        if explicit:s['caption']=explicit[1]
        if len(s['caption'])>185:s['caption']=s['caption'][:181].rsplit(' ',1)[0]+'...'
        if s['number']=='1':s['subtitle']='An unsupervised investigation of network measurement behavior and outage causes'
        if s['number']=='7':
            with (ROOT/'results/final_clustering_evaluation/branch_characterization.csv').open(encoding='utf8') as handle:
                groups={v['cause']:v for v in csv.DictReader(handle) if v['algorithm']=='complete' and v['configuration']=='signal'}
            e,c=groups['exams'],groups['cable-cut']
            s['branch_counts']=dict(exam=e,cable=c)
            s['branch_descriptions']=[f"Exam candidate: {e['total']} records ({e['target_hits']} confirmed exams; {e['unknown']} unknown).",
                f"Cable candidate: {c['total']} records ({c['target_hits']} cable cuts; {int(c['confirmed'])-int(c['target_hits'])} other confirmed; {c['unknown']} unknown)."]
        if s['number']=='13':
            with (ROOT/'results/final_clustering_evaluation/selective_metrics.csv').open(encoding='utf8') as handle:
                selected=next(v for v in csv.DictReader(handle) if all(v[k]==value for k,value in dict(phase='heldout',configuration='signal',cause='cable-cut',method='agreement',threshold='2').items()))
            with (ROOT/'results/comparative_clustering/cohort.csv').open(encoding='utf8') as handle:
                positives=sum(v['confirmed_cause']=='cable-cut' for v in csv.DictReader(handle))
            confirmed=int(selected['confirmed']);hits=round(float(selected['precision'])*confirmed)
            s['selective']=dict(precision=f"{float(selected['precision'])*100:.1f}%",recall=f"{float(selected['recall'])*100:.1f}%",
                hits=hits,confirmed=confirmed,positives=positives,missed=positives-hits,other=confirmed-hits,unknown=int(selected['unknown']),flagged=int(selected['flagged']))
        s['section']='BACKUP' if not s['number'].isdigit() else ('RESEARCH GOAL' if i<=2 else 'METHODS' if i<=6 else 'DISCOVERY' if i<=10 else 'EVALUATION' if i<=12 else 'APPLICATION' if i==13 else 'LIMITATIONS' if i==14 else 'CONCLUSIONS / NEXT STEPS')
        for image in s['images']:
            path=Path(image['path']);assert path.is_file(),path
            with Image.open(path) as im:image['pixel_width'],image['pixel_height']=im.size
            image['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        if s['number'] in ['10','11','B2','B17']:assert s['tables'],s['number']
        s['notes_full']=f"Presenter: {s['presenter']}. Estimated time {s['seconds']//60}:{s['seconds']%60:02d}. Slide {s['number']}.\n\n"
        s['notes_full']+='DELIVERY FOCUS\n'+s['delivery']+'\n\n' if s['delivery'] else ''
        s['notes_full']+='VISIBLE SLIDE CONTENT\n'+plain(s['content'])+'\n\nFIGURE CONTEXT\n'+plain(s['visual'])+'\n\nREFERENCE DETAIL\n'+plain(s['notes'])
        s['notes_full']+='\n\nSOURCES\n'+'\n'.join(s['sources'])+f'\n\nCanonical Markdown SHA256: {digest}'
    payload=dict(root=str(ROOT),source=str(source),source_sha256=digest,slides=slides,
        output=str(ROOT/'results/final_presentation.pptx'),pdf=str(ROOT/'results/final_presentation_review.pdf'),
        renders=str(ROOT/'results/figures/deck_preview_final'),revision=str(revision),
        base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        git_status=subprocess.check_output(['git','status','--short','--untracked-files=normal'],cwd=ROOT,text=True))
    path=revision/'powerpoint_manifest.json';path.write_text(json.dumps(payload,indent=2),encoding='utf8')
    return path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--figures',action='store_true',help='Regenerate the refined figures from saved research outputs first')
    p.add_argument('--prepare-only',action='store_true',help='Validate Markdown/assets and write the deck manifest without opening PowerPoint')
    p.add_argument('--render-only',action='store_true',help='Render the already-saved canonical PPTX without rebuilding it')
    args=p.parse_args()
    if args.figures:subprocess.run([sys.executable,str(ROOT/'scripts/presentation/clarity_assets.py'),str(ROOT)],check=True)
    manifest=prepare()
    if not args.prepare_only:
        command=['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/presentation/build_powerpoint.ps1'),'-Manifest',str(manifest)]
        if args.render_only:command+=['-RenderOnly']
        subprocess.run(command,check=True)
    print('Deck source and assets verified:',manifest)
if __name__=='__main__':main()
