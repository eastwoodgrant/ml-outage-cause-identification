"""Verify frozen project artifacts offline, without refitting or rewriting results."""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,re,sys
from urllib.parse import unquote,urlsplit
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True

def verify(report_dir):
    report_dir=report_dir.resolve()
    if any(report_dir.is_relative_to(ROOT/folder) for folder in ['data','results','notebooks']):
        raise ValueError('Use a separate validation report directory, outside frozen inputs/results/notebooks.')
    report_dir.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(ROOT/'notebooks/final_clustering_evaluation'))
    import validate_outputs as validation
    original_save=validation.s.save
    def save_report(name,frame):
        if name!='verification_checks.csv':raise ValueError('Unexpected scientific output during verification: '+name)
        frame.to_csv(report_dir/name,index=False)
    validation.s.save=save_report
    try:checks=validation.run()
    finally:validation.s.save=original_save

    import nbformat
    notebook_count=0
    for series in ['comparative_clustering','final_clustering_evaluation']:
        books=sorted((ROOT/'notebooks'/series).glob('*.ipynb'))
        assert len(books)==7,series
        for path in books:
            book=nbformat.read(path,as_version=4);nbformat.validate(book)
            code=[cell for cell in book.cells if cell.cell_type=='code']
            assert all(cell.execution_count is not None for cell in code),path
            assert not any(o.output_type=='error' for cell in code for o in cell.outputs),path
            notebook_count+=1
    api_book=ROOT/'notebooks/pipeline/IODA-API-walkthrough.ipynb'
    nbformat.validate(nbformat.read(api_book,as_version=4))

    broken=[];local_links=0;markdown_count=0
    for path in sorted(ROOT.rglob('*.md')):
        relative=path.relative_to(ROOT)
        if relative.parts[0] in ['.git','.venv','artifacts'] or relative.as_posix().startswith('data/raw/'):
            continue
        markdown_count+=1
        text=path.read_text(encoding='utf8')
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',text):
            target=target.strip().strip('<>');url=urlsplit(target)
            if url.scheme or url.netloc or not url.path:continue
            destination=(path.parent/unquote(url.path)).resolve();local_links+=1
            if not destination.exists():broken.append(dict(document=relative.as_posix(),target=target))
    if broken:raise AssertionError('Broken Markdown links: '+json.dumps(broken,indent=2))

    python_files=[]
    for folder in ['scripts','tools','src','tests','notebooks']:
        for path in (ROOT/folder).rglob('*.py'):
            ast.parse(path.read_text(encoding='utf-8-sig'),filename=str(path));python_files.append(path)
    deck=ROOT/'results/final_presentation.pptx'
    with ZipFile(deck) as package:
        assert package.testzip() is None
        presentation=ET.fromstring(package.read('ppt/presentation.xml'))
        ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
        slides=len(presentation.findall('p:sldIdLst/p:sldId',ns))
        assert slides==32,'Final user-supplied deck differs from the retained 32-slide presentation.'

    # This checks the saved full feature-rebuild evidence and its current inputs.
    # Actual feature recomputation is the explicit tools/build_outage_features.py command.
    provenance=ROOT/'data/processed/feature_provenance'
    recovery=json.loads((provenance/'recovery_manifest.json').read_text(encoding='utf8'))
    for item in recovery['files']:
        path=(ROOT/item['path']).resolve()
        assert path.is_relative_to(ROOT)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'],path
    evidence=provenance/'validation'
    feature_check=json.loads((evidence/'verification.json').read_text(encoding='utf8'))
    assert feature_check['status']=='passed' and feature_check['differing_cells']==0
    assert feature_check['ibr_base_count_mismatches']==0
    feature_hash=hashlib.sha256((ROOT/'data/processed/IODA-outage-features.csv').read_bytes()).hexdigest()
    assert feature_check['published_sha256']==feature_check['rebuilt_sha256']==feature_hash
    input_hashes=json.loads((evidence/'input_hashes.json').read_text(encoding='utf8'))
    for relative,expected_hash in input_hashes.items():
        path=(ROOT/relative).resolve();assert path.is_relative_to(ROOT)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected_hash,path
    import csv
    with (evidence/'column_comparison.csv').open(encoding='utf8',newline='') as stream:
        columns=list(csv.DictReader(stream))
    assert len(columns)==feature_check['columns_compared']
    assert all(int(r['observations'])==feature_check['observations'] and
               int(r['missing_mismatches'])==int(r['value_mismatches'])==0 for r in columns)

    d=validation.s.data();known=d[d.confirmed_cause.ne('')]
    result=dict(status='passed',saved_research_checks=len(checks),executed_modeling_notebooks=notebook_count,
        api_walkthrough_valid=True,python_files_valid=len(python_files),markdown_documents_checked=markdown_count,
        valid_local_markdown_links=local_links,final_deck_slides=slides,
        cohort=dict(observations=len(d),countries=d.country_code.nunique(),confirmed=len(known),unknown=len(d)-len(known)),
        no_api_requests=True,no_model_fits=True,frozen_results_rewritten=False,
        feature_rebuild=dict(status=feature_check['status'],observations=feature_check['observations'],
            columns=feature_check['columns_compared'],differing_cells=0,input_hashes_checked=len(input_hashes),
            recovered_files_checked=len(recovery['files'])))
    (report_dir/'project_verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(f'Project verified: {len(checks)} saved-research checks, {notebook_count} executed modeling notebooks, {local_links} local documentation links.')
    print('Reports:',report_dir)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report-dir',type=Path,default=ROOT/'artifacts/validation')
    args=parser.parse_args()
    verify(args.report_dir)
