"""Execute the comparative notebooks in order, then generate the synthesis."""
from pathlib import Path
import argparse
import subprocess
import sys
import nbformat
from nbclient import NotebookClient

folder = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--start", type=int, default=0, choices=range(7))
args = parser.parse_args()
for notebook in sorted(folder.glob("*.ipynb")):
    if int(notebook.name[:2]) < args.start:
        continue
    print("Executing", notebook.name, flush=True)
    book = nbformat.read(notebook, as_version=4)
    try:
        NotebookClient(book, timeout=3600, resources={"metadata": {"path": str(folder)}}).execute()
    finally:
        nbformat.write(book, notebook)
    nbformat.validate(book)
    if any(o.output_type == "error" for c in book.cells for o in c.get("outputs", [])):
        raise RuntimeError(f"Execution errors remain in {notebook}")
    print("Finished", notebook.name, flush=True)
subprocess.run([sys.executable, "-B", str(folder / "write_summary.py"),
                str(folder.parents[1])], check=True)

