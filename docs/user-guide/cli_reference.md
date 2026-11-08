# CLI reference

Captured from the implemented argparse interface, not inferred from historical scripts. Run `xpookynet-slocc COMMAND --help` for the same option declarations. No destructive command is provided.

## Top-level

```text
usage: xpookynet-slocc [-h]
                       {generate,resume,verify,inspect,audit,export-csv,version,help} ...

Ideal pure 2Q/3Q research datasets. No implicit generation or destructive
commands.

positional arguments:
  {generate,resume,verify,inspect,audit,export-csv,version,help}
    generate            Bounded generation
    resume              Resume identical scientific configuration and
                        environment

options:
  -h, --help            show this help message and exit
```

## generate

```text
usage: xpookynet-slocc generate [-h] --config CONFIG --output-dir OUTPUT_DIR
                                --run-id RUN_ID [--dry-run]
                                [--stop-after-commits STOP_AFTER_COMMITS]

options:
  -h, --help            show this help message and exit
  --config CONFIG
  --output-dir OUTPUT_DIR
  --run-id RUN_ID
  --dry-run
  --stop-after-commits STOP_AFTER_COMMITS
                        Controlled checkpoint for a recovery experiment
```

## resume

```text
usage: xpookynet-slocc resume [-h] --config CONFIG --output-dir OUTPUT_DIR
                              --run-id RUN_ID [--dry-run]
                              [--stop-after-commits STOP_AFTER_COMMITS]

options:
  -h, --help            show this help message and exit
  --config CONFIG
  --output-dir OUTPUT_DIR
  --run-id RUN_ID
  --dry-run
  --stop-after-commits STOP_AFTER_COMMITS
                        Controlled checkpoint for a recovery experiment
```

## verify

```text
usage: xpookynet-slocc verify [-h] --run-dir RUN_DIR [--report REPORT]

options:
  -h, --help         show this help message and exit
  --run-dir RUN_DIR
  --report REPORT    Create a new JSON report; existing files are never
                     overwritten
```

## audit

```text
usage: xpookynet-slocc audit [-h] --run-dir RUN_DIR --spec SPEC
                             [--report REPORT]

options:
  -h, --help         show this help message and exit
  --run-dir RUN_DIR
  --spec SPEC        Explicit complete scientific release specification
  --report REPORT    Create a new JSON report; existing files are never
                     overwritten
```

## inspect

```text
usage: xpookynet-slocc inspect [-h] --run-dir RUN_DIR [--report REPORT]

options:
  -h, --help         show this help message and exit
  --run-dir RUN_DIR
  --report REPORT    Create a new JSON report; existing files are never
                     overwritten
```

## export-csv

```text
usage: xpookynet-slocc export-csv [-h] --shard SHARD --output OUTPUT
                                  --max-rows MAX_ROWS

options:
  -h, --help           show this help message and exit
  --shard SHARD
  --output OUTPUT
  --max-rows MAX_ROWS
```

## version

```text
usage: xpookynet-slocc version [-h]

options:
  -h, --help  show this help message and exit
```

## help

```text
usage: xpookynet-slocc help [-h]

options:
  -h, --help  show this help message and exit
```

## Exit codes and semantics

Argparse usage errors return 2. Runtime/configuration/storage failures and FAIL assessments return 1. Successful operations and audit WARN return 0; zero exit is not scientific approval. Report/CSV files are created exclusively. `--dry-run` validates and estimates without generation. `--stop-after-commits` must be positive. `resume` checks compatible source/environment/configuration. See [quickstart](quickstart.md) for exercised command sequences and [configuration](configurations.md) for budgets.
