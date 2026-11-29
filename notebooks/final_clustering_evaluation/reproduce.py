from pathlib import Path
import argparse,subprocess,sys
import nbformat
from nbclient import NotebookClient
folder=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--start",type=int,default=0,choices=range(7))
args=parser.parse_args()
for p in sorted(folder.glob("*.ipynb")):
    if int(p.name[:2])<args.start:continue
    b=nbformat.read(p,as_version=4)
    print("RUN",p.name,flush=True)
    try:NotebookClient(b,timeout=3600,resources={"metadata":{"path":str(folder)}}).execute()
    finally:nbformat.write(b,p)
    nbformat.validate(b)
    assert not any(o.output_type=="error" for c in b.cells for o in c.get("outputs",[]))
    print("DONE",p.name,flush=True)
subprocess.run([sys.executable,"-B",str(folder/"write_summary.py")],check=True)
subprocess.run([sys.executable,"-B",str(folder/"validate_outputs.py")],check=True)

