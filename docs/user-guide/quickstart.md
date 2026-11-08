# Quickstart: a small complete experiment

Use a fresh working directory after [installation](installation.md). The packaged mixed-source example requests 28 exploratory circuits and 32 targeted accepted samples (four per class, with W divided between two families). “Mixed-source” means two generator engines, not mixed quantum states.

```bash
python - <<'PYCODE'
from importlib.resources import files
from pathlib import Path
Path('example.json').write_text(files('xpookynet_slocc').joinpath('examples/mixed_source.json').read_text())
PYCODE
xpookynet-slocc generate --config example.json --output-dir ./runs --run-id demo --dry-run
xpookynet-slocc generate --config example.json --output-dir ./runs --run-id demo
xpookynet-slocc inspect --run-dir ./runs/demo
xpookynet-slocc verify --run-dir ./runs/demo --report verification.json
xpookynet-slocc resume --config example.json --output-dir ./runs --run-id demo
```

The final command demonstrates completed-run resume. It does not add samples. Existing run IDs and report paths are protected from silent overwrite; choose a new directory/ID for another experiment. `inspect` is a summary, not integrity verification. Counts can include rejected exploratory requests: read accepted and rejected fields separately.

For scientific auditing, make the explicit specification in the same environment:

```bash
python - <<'PYCODE'
import json
from xpookynet_slocc.release_specification import make_release
config = json.load(open('example.json'))
with open('scientific-spec.json','x') as f:
    json.dump(make_release(config['generation']),f,indent=2)
PYCODE
xpookynet-slocc audit --run-dir "$PWD/runs/demo" --spec scientific-spec.json --report audit.json
```

Use an absolute `--run-dir` for `audit` in this RC (the shell expands `$PWD` above). The existing audit implementation mixes resolved shard paths with the supplied root; relative roots can cause false path/accounting failures. This documentation workaround preserves package code and frozen artifacts. Small samples may produce coverage WARN. Do not change thresholds to force PASS. The full release audit expects positive targeted quotas for every class; use `verify` for partial-class exploratory examples. For diagnostic CSV select an actual manifest shard:

```bash
python - <<'PYCODE'
from pathlib import Path
import subprocess
shard = next(Path('runs/demo').glob('exploratory/2q/*.parquet'))
subprocess.run(['xpookynet-slocc','export-csv','--shard',str(shard),
               '--output','small.csv','--max-rows','100'],check=True)
PYCODE
```

These command sequences are exercised in isolated temporary directories by `scripts/check_documentation.py --execute`. They do not use frozen datasets or launch a production workload.
