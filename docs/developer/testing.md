# Running tests and documentation checks

From the project root:

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python -m pytest -q tests/slocc_generation/test_dataset_storage.py tests/slocc_generation/test_standalone_cli.py
PYTHONPATH=src .venv/bin/python scripts/check_documentation.py --execute
MPLCONFIGDIR=/tmp/xpookynet-mpl .venv/bin/python scripts/check_slocc_notebooks.py --plain-python
```

The full source suite covers scientific and storage behavior, including subprocess crash fixtures. The documentation checker validates local links, navigation, source inventory and complete Python examples, and runs bounded CLI experiments in disposable directories. It checks Mermaid fence structure/basic declaration only; it is not a Mermaid renderer. Notebook Python-cell execution is not actual Jupyter kernel transport.

For installed tests, use the installed environment from an unrelated directory, with source import shortcuts removed. The historical wheel test suite ran all source tests against installed code; the extracted sdist suite excluded 66 research-evidence-dependent tests and ran 1,503. Do not present those collections as identical.

See [testing strategy](../validation/testing_strategy.md) for module mapping and [documentation verification](../validation/documentation_verification.md) for this task's measured results. Avoid rerunning multi-thousand-sample pilots merely to edit prose; preserve their original evidence and execute bounded examples plus regressions.
