# Development environment

Work in this standalone research Git root, not the separate sibling checkout. Inspect `git status --short` before editing. Keep the validated `.venv` if it works; `.venv-slocc` is not assumed usable. Check `python --version` and `sys.executable` before selecting a kernel.

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
.venv/bin/python -m jupyterlab notebooks/slocc_generation
```

The first two are regression/smoke commands; the last launches an interactive server and is not part of unattended documentation tests. For a new environment use the [installation guide](../user-guide/installation.md) and optional development/notebook extras. Do not install a full ML stack. `requirements-slocc.txt` and `environment-slocc-tested.txt` preserve earlier research setup alongside current package dependency declarations.

In VS Code choose the interpreter matching the intended environment; notebook 00 prints it. Each notebook imports package APIs and works independently. Installed-package testing must run outside the checkout without `PYTHONPATH=src`; source testing intentionally uses it. Reports must state which path was tested.

Keep generated work in temporary directories or ignored `data/slocc_generation/` and `datasets/`. Never overwrite frozen releases or candidate A; B/C are verification replicas. Read the [organization review](repository_organization_review.md) before proposing structural changes.
