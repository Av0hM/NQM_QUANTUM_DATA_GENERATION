# Interpreting records and reports

A sample ID identifies deterministic generation provenance, not a proof of unique physical state. `sample_index` is the original work index; rejected exploratory attempts do not renumber later samples. `master_seed`, generator/configuration versions, gates and parameters permit replay in a compatible environment. `run_id` identifies storage execution, while backend/schema/ordering versions describe separate contracts.

Initial labels are ordered q0→q(n−1). Pauli strings are q(n−1)→q0. `BISEPARABLE_Q0` means q0 is separated from q1–q2. `generator_engine`, topology and family describe construction; only `verified_slocc_class` carries the independently accepted physical label. Targeted `target_class` must agree but is not its source.

`ACCEPTED` classifier status differs from a `VALIDATED` Pauli result. Rejected classifications carry no verified label and may have a provisional diagnostic candidate. Small three-tangle alone does not imply W; check certificate type/status/evidence. A structural certificate is auditable ideal-model evidence, not a claim about rounding intervals or hardware.

The stored complete vector is a reference target. Negative entries are normal. Identity is excluded. Sum of squares is 3/7 for a normalized pure state. No density matrix/statevector needs to be persisted. For future missing-value experiments, only observed expectations plus masks are features; class, certificates, generator metadata and hidden references are not permitted reconstruction inputs.

The [schema reference](../architecture/schema_reference.md) lists actual Arrow types. Nested operation logs preserve chronological order and radians. JSON evidence fields retain versioned detail that does not fit a small flat table. `export-csv` is limited to 10,000 total selected rows with explicit lower limits permitted; all selected shards must share the schema. It serializes nested fields for diagnostics and never silently truncates a large dataset.
