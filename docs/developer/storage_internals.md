# Storage maintenance guide

Read [storage and recovery](../architecture/storage_and_recovery.md) before editing `parquet_writer`, `dataset_pipeline`, `dataset_schema` or `dataset_inspection`. These modules implement separate responsibilities: scientific adaptation/validation, bounded writing and publication, work/quota coordination, and read-only verification.

The authoritative durable history is immutable commit evidence, not a mutable accepted-row counter. Preserve the intent→rename→commit→manifest sequence and filesystem synchronization. An intent with a valid final shard can be reconciled; an uncommitted temporary shard cannot be treated as accepted. Rejection-only work also needs durable accounting. Disk-backed uniqueness prevents duplicate IDs through crash/restart.

A change to transaction order needs fault injection on both sides of every changed boundary, abrupt process exit tests, checksum/footer corruption tests, repeated/completed resume, incompatible-config rejection and logical equality against fresh runs. A context-managed normal close test alone is insufficient. Locks must protect the full mutation interval.

Measure record conversion, Arrow writing, checksumming/fsync and catalog replay separately before optimization. Batch memory and history metadata have different scaling. Do not remove validations, locks or durability barriers for a benchmark. Never test destructive recovery against candidate A or frozen release evidence; use isolated temporary runs.
