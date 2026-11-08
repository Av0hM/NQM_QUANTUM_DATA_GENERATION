# Verify stored data

`xpookynet-slocc verify --run-dir PATH` calls `dataset_inspection.verify_dataset`. It checks complete manifest/configuration provenance, immutable commits, checksums, Parquet schema/footer/row count, sample uniqueness, work-unit coverage, rejection accounting, split provenance, strict operations, accepted class/target consistency, certificate evidence and canonical Pauli references. It uses temporary disk-backed verification indices and does not rewrite the dataset.

Add `--report new-verification.json` to create a report; an existing report is refused. A nonzero exit code indicates failure. An interrupted run must be resumed before final verification. `inspect` is explicitly not verification and cannot establish integrity from a manifest summary alone.

On failure, retain files and exact messages. A checksum mismatch may indicate corrupted bytes; a configuration mismatch may indicate the wrong environment or run. Do not clip values, regenerate only a suspect row, or replace hashes to make the check pass. Diagnose using immutable evidence and a separate reproduction directory. See [recovery architecture](../architecture/storage_and_recovery.md).

Verification checks stored evidence and mathematical integrity conditions; it is not a claim that every published state has been independently reconstructed from hardware, that all dataset pairs were compared, or that the sampling distribution covers a manifold uniformly.
