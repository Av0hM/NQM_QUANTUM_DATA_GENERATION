# Documentation and research knowledge base

For XpookyNet Pure-State Generator **1.0.0rc1**. This additive knowledge base explains the existing implementation; it does not change scientific policy or supersede frozen release evidence. [Project README](../README.md) · [Contribution guide](../CONTRIBUTING.md) · [Changelog](../CHANGELOG.md).

## Start here

- [Quickstart](user-guide/quickstart.md)
- [Research overview](research/research_overview.md)
- [Professor briefing](professor/project_briefing.md)

## Research and mathematics

- [Scientific methodology](research/methodology.md)
- [Research overview](research/research_overview.md)
- [Sampling policies and coverage](research/sampling_and_coverage.md)
- [Structural classification certificates](mathematics/classification_certificates.md)
- [Complete ideal Pauli expectation vectors](mathematics/pauli_expectations.md)
- [Statevectors, phases and indexing](mathematics/quantum_states.md)
- [Rotation-only logical gates](mathematics/rotation_gates.md)
- [Pure-state SLOCC classification](mathematics/slocc_classification.md)
- [Constructive preparation families](mathematics/state_preparation_families.md)

## Software architecture

- [End-to-end computed walkthrough](architecture/end_to_end_walkthrough.md)
- [Module reference](architecture/module_reference.md)
- [Reproducibility and versioning](architecture/reproducibility.md)
- [Actual Arrow schema reference](architecture/schema_reference.md)
- [Source inventory](architecture/source_inventory.md)
- [Storage, publication and recovery](architecture/storage_and_recovery.md)
- [Layered system architecture](architecture/system_architecture.md)

## Using the package

- [Scientific auditing](user-guide/auditing_datasets.md)
- [CLI reference](user-guide/cli_reference.md)
- [Configuration reference](user-guide/configurations.md)
- [Generate and resume datasets](user-guide/generating_datasets.md)
- [Installation](user-guide/installation.md)
- [Interpreting records and reports](user-guide/interpreting_outputs.md)
- [Quickstart: a small complete experiment](user-guide/quickstart.md)
- [Troubleshooting](user-guide/troubleshooting.md)
- [Verify stored data](user-guide/verifying_datasets.md)

## Developing the package

- [Safely proposing a preparation family](developer/adding_preparation_families.md)
- [Safely proposing a sampling policy](developer/adding_sampling_policies.md)
- [Maintenance conventions](developer/code_conventions.md)
- [Development environment](developer/development_setup.md)
- [Notebook learning guide](developer/notebook_guide.md)
- [Numerical validation responsibilities](developer/numerical_validation.md)
- [Release process and approval boundary](developer/release_process.md)
- [Repository organization and compatibility review](developer/repository_organization_review.md)
- [Storage maintenance guide](developer/storage_internals.md)
- [Running tests and documentation checks](developer/testing.md)

## Scientific validation

- [Documentation-session verification](validation/documentation_verification.md)
- [Evidence and historical benchmark results](validation/results_and_benchmarks.md)
- [Scientific and operational limitations](validation/scientific_limitations.md)
- [Validation strategy](validation/testing_strategy.md)

## Professor resources

- [A 10–15 minute discussion and viva guide](professor/discussion_guide.md)
- [Professor’s technical briefing](professor/project_briefing.md)

## Retained history and release evidence

- [Chronological development guide](slocc_generation.md)
- [Standalone API contract](standalone/api.md)
- [Frozen scientific contract](standalone/scientific_contract.md)
- [RC validation evidence](standalone/release_validation.json)
- [RC approval decision](standalone/release_decision.json)
- [Original dataset card](slocc_dataset_release_candidate.md)
- [Phase 8 audit](slocc_phase8_audit.md)
- [Phase 8.1 scientific review](slocc_phase8_1_review.md)
- [Production approval package](slocc_production_approval_package.md)
- [Frozen release checksums](../releases/1.0.0rc1/SHA256SUMS)

Historical JSON reports are linked from [results and benchmarks](validation/results_and_benchmarks.md). The [source inventory](architecture/source_inventory.md) inventories every package module and research tool. Current docs and frozen artifact copies are intentionally distinct; no artifact was rebuilt in place.
