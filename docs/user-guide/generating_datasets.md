# Generate and resume datasets

Use the [quickstart](quickstart.md) first. The CLI requires an explicit validated configuration, output directory and run ID. There is no default large generation job and no overwrite/delete command.

Exploratory generation prepares uniform Pauli products, samples a strict rotation circuit and independently classifies it. Rejected requests are counted and kept separate; the natural accepted distribution is preserved. Targeted generation uses a requested class/family but only emits a clean row after independent classification agrees and all Pauli references validate. Internal attempts are deterministic and bounded. The same master seed/index/configuration does not depend on batch order.

For a controlled interruption in a new output directory:

```bash
xpookynet-slocc generate --config example.json --output-dir ./checkpoint-runs --run-id demo --stop-after-commits 1
xpookynet-slocc resume --config example.json --output-dir ./checkpoint-runs --run-id demo
xpookynet-slocc verify --run-dir ./checkpoint-runs/demo
```

The stop option is a safe test checkpoint, not a replacement for abrupt-crash tests. Recovery uses durable work evidence and validates committed shards. Preserve configuration/source/dependencies for resume; a different source digest or backend is rejected. Do not manually advance a manifest, delete rejection files or rename arbitrary Parquet files into a run.

Output partitions retain engine and qubit count. Class/family/split metadata stay in columns instead of creating excessively fine directory partitions. Full vectors contain 15/63 values; only accepted classifications become clean records. Keep the manifest and commits with the shards, not only the Parquet payload.

Million-scale generation and final release promotion remain outside current approval. Resource estimates and tested small-run durability do not authorize a larger production campaign.
