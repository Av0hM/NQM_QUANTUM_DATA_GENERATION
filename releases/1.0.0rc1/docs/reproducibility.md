# Reproducibility — 1.0.0rc1

The authoritative executed results are in release_validation.json. No Git revision is fabricated: the active research workspace is not a Git checkout. Source SHA-256 is computed by the existing dataset pipeline from package .py files; wheel/sdist hashes identify artifact bytes separately.

Reference environment: Linux, Python 3.14.8, NumPy 2.5.4, Qiskit 2.6.1, PyArrow 26.0.1. Full dependency snapshot: reference_environment.json. Runtime pins for the validated scientific stack: reference_requirements.txt. Declared minimum versions in pyproject.toml are compatibility targets; only the installed reference environment was executed. Optional notebook/visualization tools do not become runtime requirements.

Backend: Qiskit reference statevectors and validated bitmask Pauli expectations for the release pilot. Existing API defaults remain Qiskit. State calculations use complex128 and float64. Algorithm versions exploratory_v1/targeted_v1, classifier pure_slocc_v1, storage schema slocc_dataset_v1 (storage software slocc_storage_v1), ordering pauli_IXYZ_lexicographic_no_identity_v1 and split policy slocc_split_v1 remain unchanged. Per-sample RNG is deterministic from configuration, seed and index; rejection accounting and targeted attempt streams are preserved.

Resume compatibility is strict on generation configuration and software/source environment. Package changes intentionally alter source digest even if scientific algorithms are unchanged. Do not resume frozen Phase 8 evidence under new source; use its frozen source/environment. Logical record comparison across release experiments includes labels, certificates, all Pauli values, gate logs, parameters, identity and splits; physical Parquet checksums provide artifact integrity, not a cross-library byte-reproducibility guarantee.

Build tooling: the research venv initially lacked build/setuptools/wheel. A PyPI installation attempt failed with DNS resolution errors. The local Conda Python build 1.5.1 and setuptools installation built via `python -m build --no-isolation`. Build tools were not injected into the functioning research venv. Both wheel and sdist were inspected.

Independent installation: a new temporary venv installed the built wheel using `pip --no-index --no-deps`. Scientific/notebook dependency trees were copied offline from the validated environment, excluding source-tree .pth hooks and xpookynet packages. `pip check` passed. Imports resolved to the installed site-packages, and commands ran from /tmp with no source PYTHONPATH. This independently tests the wheel and CLI; it does not establish fresh online/offline dependency resolution from a complete wheelhouse. Such resolution remains unverified due network restrictions.

Storage tests run on the local POSIX filesystem with single-writer locks, fsync, atomic rename, durable intents and immutable commits. Existing before/after-rename, manifest, corruption, duplicate-ID, rejection and quota recovery regressions are retained. The installed CLI pilot compares uninterrupted, checkpoint/resumed and independently fresh runs; existing process-exit fault tests are separately executed. No cloud/network filesystem or power-loss hardware test is claimed.

Notebook Python cells are executed against installed imports where available; kernel socket restrictions are reported separately. Plain-cell smoke success is not actual Jupyter transport validation. No formal interval proof, full SLOCC manifold coverage, exact global duplicate freedom, hardware validation or million-scale recovery guarantee is inferred.

Distribution scope: the sdist includes scientific/storage tests and the lightweight
helper required by their synthetic audit test. The historical Phase 8.1 review test
module is research-checkout-only because it depends on frozen approval evidence;
that evidence is deliberately not redistributed or rewritten. All original tests
remain executed in the research checkout. Large data, internal reports with local
paths, logs, virtual environments and caches are excluded from wheel and sdist.
