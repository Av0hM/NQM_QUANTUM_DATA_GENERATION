# Safely proposing a sampling policy

This is an extension procedure, not an implemented new distribution. The current exploratory dispatcher supports only `uniform_0_2pi_v1`; targeted laws are family-specific. Begin by defining the probability law, support, parameter units, normalization and why it serves the research question. Distinguish a circuit-angle law from a state-manifold measure.

A reviewed implementation would need a new stable distribution ID, validated configuration, deterministic draw order, serialization of all parameters and a generator-version decision. Preserve old IDs and their draws; inserting random draws into an old path changes every downstream choice. Add fixed-seed single/batch-order tests and distribution sanity checks with justified tolerances, not claims of statistical proof from a tiny sample.

Update configuration hashes, provenance, documentation and independent reference fixtures. Compare acceptance/rejection distributions without relaxing classifier thresholds. State whether boundary concentration increases ambiguity. Keep exploratory frequencies natural; do not silently retry until a desired class appears. Review resume compatibility and release policy before deployment. No new policy is introduced by this guide.
