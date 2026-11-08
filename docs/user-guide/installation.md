# Installation

The package is `xpookynet-slocc`; imports use `xpookynet_slocc`. The release candidate is **1.0.0rc1**. Licensing/publication approval is pending; the local wheel does not imply a license grant or authorization to redistribute.

Check the interpreter before creating a new environment:

```bash
python3 --version
python3 -m venv .venv-generator
source .venv-generator/bin/activate
python -m pip install releases/1.0.0rc1/xpookynet_slocc-1.0.0rc1-py3-none-any.whl
xpookynet-slocc version
xpookynet-slocc --help
```

Run from the repository for that relative wheel path. Do not overwrite a working environment. Dependency installation may require network access; offline environments need compatible wheels already available. The independent historical installation copied validated dependencies because DNS prevented fresh resolution; see the [release validation](../standalone/release_validation.md).

Runtime requirements from [pyproject.toml](../../pyproject.toml): Python ≥3.11,<3.15, NumPy ≥2.2,<3, Qiskit ≥2.2,<3, PyArrow ≥20,<30. Declared bounds are compatibility targets, not an executed minimum-version matrix. The tested environment uses Python 3.14.8, NumPy 2.5.4, Qiskit 2.6.1, PyArrow 26.0.1. Check the frozen [environment](../standalone/reference_environment.json) for the full record. Linux/Python 3.11–3.13 installation has not been independently established by the release evidence.

From a source checkout, optional extras are `python -m pip install '.[dev]'`, `'.[notebooks]'`, or `'.[visualization]'`. Runtime installation does not require TensorFlow, CUDA, Aer, pandas, Matplotlib or Jupyter. Notebooks remain optional research artifacts in the checkout. Do not infer that all new documentation is inside the frozen wheel/sdist; those artifacts are preserved byte-for-byte.

Continue with the [quickstart](quickstart.md). The current documentation validation uses the existing working environment and tests wheel CLI behavior where available; it does not repeat an online dependency installation.
