# Contributing to XpookyNet Pure-State Generator

Start with the [developer setup](docs/developer/development_setup.md), [architecture](docs/architecture/system_architecture.md) and [scientific contract](docs/standalone/scientific_contract.md). Version 1.0.0rc1 is a research release candidate; licensing and public redistribution approval remain pending.

Keep changes small and explicit. Preserve public imports, strict six-gate logs, qubit/Pauli ordering, deterministic streams, numerical policies, certificate semantics and durable work accounting. New scientific policies/families require a derivation, independent tests and separate review. Do not “fix” a rejected sample by relaxing tolerances. Never modify the sibling checkout, frozen candidate, release checksums or historical evidence as part of cleanup.

Before a change inspect Git status and relevant tests. Afterward run the [documented regression commands](docs/developer/testing.md), inspect the diff and report exact outcomes/limitations. Documentation-only changes should not touch package files because their digest is part of resume compatibility. Generated data/logs stay in ignored or temporary directories; no secrets or machine environments belong in commits.

A review should state the problem, resulting behavior, compatibility impact, validation and unresolved scientific questions. Do not claim statistical coverage or performance improvements without measurements. Promotion, publication and production generation need explicit approval under the [release process](docs/developer/release_process.md).
