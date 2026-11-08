# XpookyNet Pure-State Generator — 1.0.0rc1

An installable CPU research package for verified **ideal pure two- and three-qubit** states, SLOCC labels and complete 15/63 Pauli expectation references. It preserves exploratory and class-targeted provenance, numerical rejection, structural certificates and local POSIX crash recovery.

This is a **release candidate**, not an approved final release. Scientific-policy approval and licensing decisions remain pending. No license grant or public distribution approval is implied. No mixed states, shot noise, hardware acquisition, ML training or density-matrix reconstruction are provided.

```bash
python -m pip install ./xpookynet_slocc-1.0.0rc1-py3-none-any.whl
xpookynet-slocc version
xpookynet-slocc --help
```

Optional extras: `.[dev]`, `.[notebooks]`, `.[visualization]`. Python 3.11–3.14 is the declared compatibility range; only the recorded Python 3.14 environment has been validated here. Linux/local POSIX is the validated storage target.

See [standalone user guide](docs/user_guide.md), [API reference](docs/api.md), [scientific contract](docs/scientific_contract.md), and [release decision](docs/release_decision.json). Detailed historical development notes remain in the research workspace. Large datasets are excluded from distribution; A is the candidate and B/C are verification replicas, never additional training data.
