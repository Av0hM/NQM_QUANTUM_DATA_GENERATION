# Maintenance conventions

Use explicit physical qubit indices, radians, chronological operation logs and documented Qiskit little-endian ordering. Initial labels are q0-first; Pauli strings are rightmost-q0. Preserve these distinct conventions in names and tests.

Validate configuration at boundaries. Prefer immutable sampling/policy dataclasses and pure mathematical helpers; structured results retain validation status, reason and margins. Never silently normalize inputs, clip outputs, replace a verified label with a requested label, or discard rejection accounting. Internal underscore helpers are not an invitation to bypass validation.

Use `numpy.random.Generator` and the existing per-sample SeedSequence architecture. Do not add global RNG or Python `hash()` to identity/split decisions. Version any intentional sampling change. Preserve float64 references and complex arithmetic through the hyperdeterminant before taking absolute values.

Infrastructure must not regenerate scientific records during adaptation. Do not weaken schema checks or durability barriers to improve throughput. Public APIs and old import paths remain compatible unless a separately reviewed versioned change is approved. Source formatting/refactors alter the source digest used for resume, so they are not neutral changes to an ongoing run.

Tests should use independent analytical states or reference backends, fixed seeds and bounded workloads. Document what a test proves and what it does not. A duplicate implementation of a formula is not automatically an independent scientific validation. Record genuine benchmark measurements, environment and variance.
