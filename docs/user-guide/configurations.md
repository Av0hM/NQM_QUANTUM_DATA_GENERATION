# Configuration reference

Two configuration layers coexist deliberately. `dataset_pipeline.run_dataset` accepts the scientific generation dictionary; the canonical CLI accepts an envelope containing exactly `version`, `generator_versions`, `generation`, `budget`. Do not pass a historical bare pilot config to the CLI without the documented envelope.

The envelope version is `slocc_cli_config_v1`, with generator versions `['exploratory_v1','targeted_v1']`. Generation contains a master seed, jobs, explicit execution backend, batch/shard/row-group sizes and split proportions. The recommended backend uses Qiskit statevector and bitmask observables. Existing Python observable APIs still default to Qiskit.

Each job includes `job_id`, `engine`, `config`, `count`, `max_requests`, `start_index` and `index_step`. Exploratory count means requests, not accepted rows. Targeted count means accepted quota, constrained by request count and each generator request's `max_attempts`. Unique job/index schedules avoid repeating samples; never use accepted row count as a missing-work cursor.

| Packaged example | Intended use |
|---|---|
| `exploratory_2q.json` | Small 2Q G0/G1/G3 ensemble |
| `exploratory_3q.json` | Small 3Q G0–G3 ensemble |
| `eight_class_targeted.json` | All eight categories, both W families |
| `mixed_source.json` | Small separate-source end-to-end example |
| `release_pilot.json` | Historical bounded release experiment; not the quickstart default |

Files are installed in [package examples](../../src/xpookynet_slocc/examples). Use `importlib.resources.files` to copy them outside a checkout. Preserve their full sampling fields rather than guessing defaults from a report.

All budget fields are positive integers: `max_accepted`, `max_attempts`, `max_disk_bytes`, `reserve_bytes`, `max_rss_mib`, `max_runtime_seconds`, `max_shards`, `checkpoint_seconds`. The CLI estimates payload/attempt/temp-shard overhead and checks free space before starting. Runtime checks happen at publication hooks/checkpoints and are soft limits, not OS-enforced quotas. Scientific audit scratch is excluded from that estimate. Direct Python orchestration requires caller-managed budgets.

Changing generation configuration, source or numerical backend is incompatible with resume. A new experiment needs a new run ID and explicit config. Sampling policies and class-boundary tolerances are distinct; changing one to satisfy quotas would change the scientific experiment.
