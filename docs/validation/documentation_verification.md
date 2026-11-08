# Documentation-session verification

This is new verification for the documentation/organization task, separate from the [historical RC report](../standalone/release_validation.json). The [machine-readable report](documentation_verification.json) records scope, results and preservation hashes.

| Check actually executed | Result |
|---|---|
| Initial source suite | **1,569 passed in 15.83 s** |
| Final source suite | **1,569 passed in 17.43 s** |
| Existing installed-wheel environment, pytest from `/tmp`, empty PYTHONPATH | **1,569 passed in 14.52 s** |
| Installed import provenance | `site-packages/xpookynet_slocc`, version 1.0.0rc1; original source digest retained |
| Notebook fresh-process Python-cell smoke execution | **12/12 passed**; actual Jupyter transport not tested |
| Complete Python examples in new guides | **3/3 executed**, including initialization, CNOT-equivalent phase and W amplitudes |
| Computed walkthrough | **2 deterministic samples**, independent classifications, full references, exact Parquet/Python round trips and fixture equality |
| Installed CLI bounded quickstart | **58 accepted rows**, all eight classes, 2 rejected exploratory requests; verify PASS, audit WARN |
| Fresh / checkpoint-resumed / independent fresh examples | Scientific rows identical after excluding execution `run_id`; rejected-attempt JSONL identical; unique IDs |
| CSV diagnostic export | **4 rows**, explicit 100-row ceiling |
| Frozen candidate A read-only verification | **11,871 rows**, **129 rejected attempts**, PASS |
| Preservation snapshot | **1,209 pre-existing files unchanged**, including source/tests/notebooks/configs/evidence/datasets/releases |
| Frozen `SHA256SUMS` | **All 20 listed artifacts OK** |
| Sibling checkout | HEAD and clean status unchanged |

The installed test process uses the existing isolated wheel environment, not a fresh online install. Existing subprocess fixtures retain their own documented import behavior. No build artifacts were rebuilt or replaced. Source and installed tests include scientific, storage, crash/corruption, CLI and reproducibility regressions; no numerical threshold was changed.

## Documentation checks

The lightweight checker covers 45 Markdown documents, local file-link targets, index coverage, all 34 package modules in the AST reference, Python syntax/execution, shell grammar and actual argparse options, duplicate section headings, Markdown table structure, package version and nine Mermaid diagrams. Exact link/block counts are in the JSON report. Mermaid checks validate fences/declarations/delimiters only; no full renderer was used. External web availability and arbitrary anchor resolution are not claimed. The two primary papers were looked up for accurate bibliographic identifiers.

The module reference is generated from signatures, dataclass fields, docstrings and static imports. Caller/test associations are not measured line coverage. The professor briefing is Markdown (about 2,856 words plus diagrams); page count depends on a future typesetting choice and has not been visually rendered as PDF.

## Issue found and resolved in the documentation

The installed RC audit failed when supplied a relative run path: resolved shard paths were compared against a relative root, causing subpath errors and cascading accounting failures. Verification of the same generated records succeeded. Using an **absolute audit root** passed and returned the expected scientific WARN. New quickstart/troubleshooting pages document that workaround. The original scientific implementation and frozen guides were not silently patched; a future reviewed path-normalization fix remains recommended.

This is a documentation compatibility finding, not evidence that generated rows are corrupted. It does mean that an unqualified claim that every old relative-path audit example works would be false.

## Retained artifact identity

- Wheel SHA256: `ad67fd51d6796737fdfb0fef759b686559f49a97af9ab786c9b0918e143c4faa`
- Sdist SHA256: `2b604d188b40ab07f62c3ab2d6544ab4d662dd964a58df43d1664c6c682e4732`
- Current package-source digest: `e24c75cc8ccc3b8bc25f49627381ebb9559b40e46ce71fa1f01f66a1099d3d83`

The frozen Phase 8 candidate preserves its earlier source/environment provenance; it is not rewritten to claim the current RC digest. No committed split, scientific policy, certificate or public API changed. README and quickstart ignore rules were updated; knowledge-base files and three documentation tools were added. No move/deletion/refactor was applied. License, professor policy approval, final promotion and production authorization remain pending.
