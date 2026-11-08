"""Execute each notebook in a fresh kernel using this script's Python.

Outputs are kept in memory; source notebooks remain clean. No user kernel
registration or global Jupyter configuration is modified.
"""
import argparse
import json
import os
import socket
import subprocess
from pathlib import Path
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plain-python", action="store_true", help="Execute cells in fresh Python processes; does not validate Jupyter transport")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    paths = sorted((root / "notebooks" / "slocc_generation").glob("[0-9][0-9]_*.ipynb"))
    if not paths:
        raise RuntimeError("No SLOCC notebooks found")
    if args.plain_python:
        for path in paths:
            print(f"RUN {path.name}", flush=True)
            notebook = nbformat.read(path, as_version=4)
            nbformat.validate(notebook)
            code = "\n\n".join(cell.source for cell in notebook.cells if cell.cell_type == "code")
            subprocess.run([sys.executable, "-c", code], cwd=path.parent,
                           env={**os.environ, "MPLBACKEND": "Agg"}, check=True, timeout=120)
            print(f"PASS {path.name} (plain Python cells)", flush=True)
        print(f"{len(paths)} notebooks' code cells passed; Jupyter kernel transport NOT tested")
        return
    # Fail promptly in sandboxes that prohibit Jupyter sockets.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
    with tempfile.TemporaryDirectory(prefix="slocc-kernel-") as directory:
        spec = Path(directory) / "slocc-check"
        spec.mkdir()
        (spec / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "SLOCC smoke test", "language": "python",
            "env": {"MPLBACKEND": "Agg"},
        }))
        for path in paths:
            print(f"RUN {path.name}", flush=True)
            manager = KernelManager(kernel_name="slocc-check", kernel_spec_manager=KernelSpecManager(kernel_dirs=[directory]))
            notebook = nbformat.read(path, as_version=4)
            nbformat.validate(notebook)
            NotebookClient(notebook, km=manager, timeout=120, startup_timeout=30,
                           resources={"metadata": {"path": str(path.parent)}}).execute(cleanup_kc=True)
            print(f"PASS {path.name}", flush=True)
    print(f"{len(paths)} notebooks executed successfully using {sys.executable}")


if __name__ == "__main__":
    main()
