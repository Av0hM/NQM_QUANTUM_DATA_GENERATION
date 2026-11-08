# End-to-end computed walkthrough

These are actual deterministic outputs from `scripts/document_computed_examples.py`, not invented records. The complete source/storage records and unrounded float64 references are in the [fixture](../validation/fixtures/documented_samples.json). The script generates only two samples in a temporary run, verifies its manifest, reads both Parquet rows and checks exact Python-record equality. No frozen output is changed.

Reproduce from the checkout:

```bash
PYTHONPATH=src .venv/bin/python scripts/document_computed_examples.py --check
```

Master seed is 123 and sample index is 7 for both independent configurations. Source digest is `e24c75cc8ccc3b8bc25f49627381ebb9559b40e46ce71fa1f01f66a1099d3d83`. Displayed table decimals are rounded for reading only; persisted fixture values are not rounded.

## 2Q exploratory: ENTANGLED

Configuration:

```json
{
  "angle_distribution_id": "uniform_0_2pi_v1",
  "controlled_axes": [
    "X",
    "Y",
    "Z"
  ],
  "controlled_gate_count": 3,
  "interaction_pair": null,
  "local_axes": [
    "X",
    "Y",
    "Z"
  ],
  "local_gate_count": 4,
  "n_qubits": 2,
  "topology_group": "G3"
}
```

Sample ID: `exploratory-317905153c0e3f9a4e603e66fad0174744d3219d855aaa3f58034090ab2c4ecc`. Initial q0-first labels: `['Y-', 'X-']`. Logical depth: 6. Split: `train`.

### 2Q complete chronological gate log

| Position | Gate | Radians | Control | Target |
|---:|---|---:|---:|---:|
| 0 | RX | 1.57079632679 | None | 0 |
| 1 | RY | -1.57079632679 | None | 1 |
| 2 | RX | 3.89003161391 | None | 0 |
| 3 | RY | 0.374701297427 | None | 1 |
| 4 | CRY | 0.879020755828 | 1 | 0 |
| 5 | CRY | 4.61941236834 | 0 | 1 |
| 6 | CRZ | 1.91395504036 | 0 | 1 |
| 7 | RZ | 5.59771066612 | None | 0 |
| 8 | RZ | 4.01229452208 | None | 1 |

### 2Q simulated statevector

Components below are [real, imaginary], ascending Qiskit basis index.

```json
[
  [
    -0.07005949558386124,
    -0.7543067533962143
  ],
  [
    -0.14838129725009788,
    0.09750261752057376
  ],
  [
    0.25963178176749135,
    -0.39987106880824225
  ],
  [
    -0.31813117049199263,
    -0.2570529977459879
  ]
]
```

Independent status `ACCEPTED`; concurrence `0.4884754336956968`; three-tangle `None`. Schmidt spectra `[[0.9676201856518906, 0.25241072940546844]]`. Certificate `DISCONNECTED_CIRCUIT` / `VALIDATED`.

### 2Q complete Pauli reference

| Observable | Expectation |
|---|---:|
| IX | -0.0859205394234 |
| IY | -0.625413155549 |
| IZ | 0.602385089828 |
| XI | 0.611154303346 |
| XX | 0.277343890098 |
| XY | -0.511956193232 |
| XZ | 0.52258880074 |
| YI | 0.586034501736 |
| YX | -0.375881754798 |
| YY | -0.587395795961 |
| YZ | 0.309392585315 |
| ZI | 0.210821561875 |
| ZX | -0.166684916697 |
| ZY | 0.150389160369 |
| ZZ | 0.482341392859 |

Squared sum `2.9999999999999996`; status `VALIDATED`. The adapter preserves the same sample ID, gate log and class; fixed-size Arrow references round-trip exactly. Full typed row and certificate evidence are in the fixture.

## 3Q targeted: W

Configuration:

```json
{
  "amplitude_distribution": "uniform_amplitude_angles_v1",
  "boundary_margin": 0.03,
  "dirichlet_alpha": 1.0,
  "family": "vacuum_w",
  "initial_pauli_policy": "uniform",
  "local_rotation_layers": 1,
  "max_attempts": 3,
  "n_qubits": 3,
  "phase_distribution": "uniform_0_2pi_v1",
  "qubit_permutation": null,
  "strength_strata": 20,
  "target_class": "W"
}
```

Sample ID: `targeted-5ce4c5366607a7f249d7a028b16e70048ea970318e7ac5c4c794be540adcd1fe`. Initial q0-first labels: `['X-', 'X+', 'Z+']`. Logical depth: 12. Split: `train`.

### 3Q complete chronological gate log

| Position | Gate | Radians | Control | Target |
|---:|---|---:|---:|---:|
| 0 | RY | -1.57079632679 | None | 0 |
| 1 | RY | 1.57079632679 | None | 1 |
| 2 | RY | -1.57079632679 | None | 1 |
| 3 | RY | 1.57079632679 | None | 0 |
| 4 | RY | 0.727057961324 | None | 2 |
| 5 | CRY | 2.01232507327 | 2 | 0 |
| 6 | CRX | 3.14159265359 | 0 | 2 |
| 7 | RZ | 1.57079632679 | None | 0 |
| 8 | CRY | 0.411759792034 | 0 | 1 |
| 9 | CRX | 3.14159265359 | 1 | 0 |
| 10 | RZ | 1.57079632679 | None | 1 |
| 11 | RZ | 1.95796242433 | None | 2 |
| 12 | RZ | 0.318086561022 | None | 0 |
| 13 | RZ | 1.29078040301 | None | 1 |
| 14 | RZ | 2.1291768839 | None | 0 |
| 15 | RY | 4.36817775937 | None | 0 |
| 16 | RZ | 4.88774313856 | None | 0 |
| 17 | RZ | 1.44985630545 | None | 1 |
| 18 | RY | 5.11858838077 | None | 1 |
| 19 | RZ | 5.25023366612 | None | 1 |
| 20 | RZ | 6.24027594291 | None | 2 |
| 21 | RY | 2.4801129297 | None | 2 |
| 22 | RZ | 1.37472565539 | None | 2 |

### 3Q simulated statevector

Components below are [real, imaginary], ascending Qiskit basis index.

```json
[
  [
    -0.023078219730220978,
    -0.12270286267480393
  ],
  [
    0.3048972288240859,
    -0.05608951437816079
  ],
  [
    0.09047440381865768,
    0.03179043041491054
  ],
  [
    -0.07925449263606194,
    0.20909173598376563
  ],
  [
    0.26362128733694984,
    0.1362638671749511
  ],
  [
    -0.02874628695844611,
    0.6685364428368311
  ],
  [
    -0.16829172933111552,
    0.14306908845391542
  ],
  [
    -0.4236843393970375,
    -0.25490298721987525
  ]
]
```

Independent status `ACCEPTED`; concurrence `None`; three-tangle `1.5515838457795457e-17`. Schmidt spectra `[[0.9982644233599614, 0.05889092505474827], [0.9997685961963444, 0.02151171912217461], [0.9983599834214866, 0.057248087327433334]]`. Certificate `W_ROTATION_TEMPLATE_V1` / `VALIDATED`.

### 3Q complete Pauli reference

| Observable | Expectation |
|---|---:|
| IIX | 0.235351064133 |
| IIY | 0.687629816413 |
| IIZ | -0.676720518372 |
| IXI | -0.44996762782 |
| IXX | -0.0879328654432 |
| IXY | -0.294358267534 |
| IXZ | 0.326532027591 |
| IYI | 0.841796042736 |
| IYX | 0.198297446565 |
| IYY | 0.593080653519 |
| IYZ | -0.557732278986 |
| IZI | 0.295056599104 |
| IZX | 0.0981092823173 |
| IZY | 0.187825091011 |
| IZZ | -0.203725595254 |
| XII | -0.198927021916 |
| XIX | -0.0236342407586 |
| XIY | -0.217462756429 |
| XIZ | 0.0650000516997 |
| XXI | 0.0833853483311 |
| XXX | 0.0159391683418 |
| XXY | 0.0940666156152 |
| XXZ | -0.0253383379794 |
| XYI | -0.164817944987 |
| XYX | -0.0148026872008 |
| XYY | -0.178675566381 |
| XYZ | 0.0532202859183 |
| XZI | -0.0773386750107 |
| XZX | -0.0108997447643 |
| XZY | -0.0836922359849 |
| XZZ | 0.0288346326171 |
| YII | 0.717020321228 |
| YIX | 0.10326687276 |
| YIY | 0.487581702856 |
| YIZ | -0.527034256653 |
| YXI | -0.336922535342 |
| YXX | -0.0328877405496 |
| YXY | -0.222890690092 |
| YXZ | 0.256906939903 |
| YYI | 0.597600985999 |
| YYX | 0.0890637726773 |
| YYY | 0.415212781189 |
| YYZ | -0.430185070005 |
| YZI | 0.208679289426 |
| YZX | 0.0462410586421 |
| YZY | 0.128827689314 |
| YZZ | -0.165046480798 |
| ZII | -0.658212343251 |
| ZIX | -0.238061175932 |
| ZIY | -0.447057042311 |
| ZIZ | 0.434072245411 |
| ZXI | 0.282443251431 |
| ZXX | 0.0958335983584 |
| ZXY | 0.17708747688 |
| ZXZ | -0.206917771113 |
| ZYI | -0.563100256032 |
| ZYX | -0.197428401135 |
| ZYY | -0.394563104834 |
| ZYZ | 0.361978906753 |
| ZZI | -0.190056453843 |
| ZZX | -0.0966323006118 |
| ZZY | -0.118748193627 |
| ZZZ | 0.124294840083 |

Squared sum `7.000000000000003`; status `VALIDATED`. The adapter preserves the same sample ID, gate log and class; fixed-size Arrow references round-trip exactly. Full typed row and certificate evidence are in the fixture.

The W log contains initial preparation, explicit inverse adaptation, the vacuum-W core, RZ phases and local Euler rotations. Its certificate reconstructs those stages, binds exact replay and checks the independent analytical vector. The requested W label is never substituted for classification.

## Publication and read-back

The run manager writes one partition for exploratory 2Q and one for targeted 3Q. Each closed shard is validated, synchronized, covered by a durable intent, atomically published and committed. The manifest records both work units. `verify_dataset` returned PASS; two read-back rows exactly matched `adapt_sample` output, including nested evidence. Temporary files are discarded after the check; the documentation fixture is a small scientific example, not a production dataset.

The low-level enrichment API expects the caller to attach the classification result for the same state; its structured checks do not authenticate an arbitrary external result. Use the integrated generator/pipeline rather than mixing unrelated objects.
