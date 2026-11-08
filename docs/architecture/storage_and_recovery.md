# Storage, publication and recovery

## Record representation

`dataset_schema.py` defines separate 2Q/3Q schemas under `slocc_dataset_v1`. Each has typed identity/provenance, qubit count, initial labels, nested ordered operations, counts/depth/edges, engine/family, target/verified class, classifier status and invariants, split/group information, and certificate metadata. Expectations use fixed-size Arrow lists of **15 or 63 float64** elements. Versioned canonical JSON retains complex sampling/classification/certificate/reference/source evidence; the dataset is not just an opaque JSON blob. Statevectors and full density matrices are not production columns.

`adapt_sample` converts existing validated objects; `validate_record` independently checks storage-level integrity, operation serialization, ordering, accepted class/target agreement and Pauli consistency. It does not repair a bad scientific record. Source metadata remains queryable. See [schema snapshot](schema_reference.md) for actual installed field types.

Parquet is a typed columnar format: analyses can scan selected fields instead of loading every nested log. Compression is Snappy by default. Batches and row groups are bounded by configuration; each shard is independently readable after publication. Total run metadata still grows with history, so bounded row buffering is not a universal constant-memory claim.

## Commit protocol

```mermaid
sequenceDiagram
  participant R as Run manager
  participant W as Parquet writer
  participant FS as Local POSIX filesystem
  R->>W: Validated records and work evidence
  W->>FS: Write recognizable temporary shard
  W->>FS: Close; validate schema/footer/count
  W->>FS: fsync payload; SHA256
  W->>FS: Publish durable intent; synchronize
  W->>FS: Atomic rename to final shard; directory fsync
  W->>FS: Immutable commit evidence; directory fsync
  W-->>R: Committed shard/work coverage
  R->>FS: Atomic manifest replacement
```

A Parquet close alone is not a durable commit. The temporary file is on the destination filesystem so rename is atomic under the documented local POSIX model. Intent evidence bridges the gap between final filename publication and commit/manifest publication. File names cannot silently replace committed different content. A local exclusive lock prevents simultaneous writers.

## Restart model

```mermaid
flowchart TD
  A[Acquire run lock] --> B[Check configuration and environment]
  B --> C[Scan durable intents and commits]
  C --> D{Intent has final shard?}
  D -->|Yes| E[Validate checksum/footer/schema and finish commit]
  D -->|No| F[Discard uncommitted temporary work]
  E --> G[Rebuild disk-backed identity/work catalog]
  F --> G
  G --> H[Reconcile manifest and rejection accounting]
  H --> I[Generate only missing work units]
  C -->|Corruption or unexplained shard| J[Fail; do not repair scientific data]
```

The manager uses `job_id:sample_index` work identities, not accepted row count alone. Exploratory rejection leaves a completed work unit with no clean row. Targeted accepted-slot quotas and internal attempts remain distinct. Commit evidence preserves attempts/reasons; resume must not double-count them. SQLite-backed catalogs support uniqueness and recovery without collecting every Python record in RAM. Completed-run resume still scans/validates history and is not free.

`verify_dataset` is read-only and reconstructs verification indices in temporary storage. It requires final complete evidence, validates work coverage, checksums, schema, rows, uniqueness and rejection records. `inspect_dataset` merely reads a summary; its verification status explicitly says NOT_PERFORMED. An interrupted run should be resumed before final verification.

## Limits

The protocol is tested with process fault injection around rename/commit/manifest and corruption fixtures. It is not a physical power-cut experiment. Guarantees depend on local POSIX atomic rename, fsync and locking semantics; network filesystems/cloud object stores are not supported by extrapolation. Hardware/filesystem failures may still require external backup. Never delete immutable commits or rewrite a manifest to make an inconsistency disappear. Preserve failed evidence and investigate.

Repeated catalog scans and manifest history can become significant with many shards. Phase 8.1 separately measured real small-shard workloads and synthetic catalogs; those are not million-row recovery calibration. No durability step was removed for speed.
