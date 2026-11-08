# Repository organization and compatibility review

## Scope and rollback plan

The active project is the `NQM_QUANTUM_DATA_GENERATION` Git root, baseline commit `ee25edc` (V 1.0.0rc1). `../xpookynet` is a separate, initially clean Git checkout. No synchronization is authorized. The baseline source suite passed **1,569 tests in 15.83 s** in this documentation session. The current repository has Git metadata; older release reports describing a non-Git workspace describe their original environment.

Before documentation edits, 1,209 file hashes were saved under the ignored `data/slocc_generation/documentation/preservation_before.json`: package, tests, notebooks, configurations, historical docs, release artifacts and generated datasets. The sibling HEAD/status were also recorded. Final verification compares these exact files; new documentation is additive. README is the only existing introductory file intentionally replaced. No production moves, deletions or API edits are planned. Rollback consists of reverting the documentation change set, not restoring scientific data or rebuilding releases. Review `git diff` before committing; never run a broad cleanup against ignored datasets.

## Findings and disposition

| Priority | Finding | Treatment and compatibility risk |
|---|---|---|
| Must fix | A chronological developer guide is difficult for a new reader to navigate | Add audience-specific indexes and topic guides; retain original paths as evidence. |
| Must fix | Historical test counts can be confused with current independent checks | Link exact reports and distinguish newly executed checks. |
| Must fix | Generic API/helper inventory can imply unsupported public contracts | AST reference labels helpers as navigation; supported examples remain explicit. |
| Recommended | Large pipeline, audit and targeted modules have several responsibilities | Document boundaries now. Any future extraction needs import shims and regression review; defer source moves. |
| Recommended | Historical pilot scripts and canonical CLI coexist | Keep scripts for reproducibility; direct users to `xpookynet-slocc`. No wrapper deletion. |
| Recommended | Runtime provenance includes a historical source note about Git availability | Preserve the validated implementation and report original vs current workspace context separately. |
| Recommended | All scientific helpers are in one flat package | Layer diagrams and module index solve discovery without import churn. |
| Recommended | Frozen artifacts contain earlier docs, not this new knowledge base | Keep artifact bytes/checksums unchanged. A later separately approved RC build may include updated docs. |
| Cosmetic | Long one-line functions and compact formatting in some infrastructure modules | Defer formatting: source digest is a resume compatibility input. |
| Compatibility | Configurations/examples appear in research and packaged locations | Retain distinct research and small CLI envelopes; do not merge incompatible formats. |
| Compatibility | `test_release_readiness.py` uses frozen research evidence and is excluded from sdist | Document 66-test difference; do not claim identical sdist/source collection. |
| Compatibility | Local path/version details exist in historical reports | Retain as provenance, not portable setup instructions. New guides use relative paths. |

## Proposed moves, deletions and refactors

No moves or deletions are applied. A future proposal could separate storage recovery internals or consolidate duplicated documentation, but only with reviewed import compatibility, source-digest implications, link redirects and a new release artifact. Existing reports, datasets, notebooks and release copies are never candidates for cleanup simply because a newer guide exists. No obsolete scientific file has been proven safe to remove.

The clean retained layout is `src/`, `tests/`, `notebooks/`, `configs/`, `scripts/`, `docs/`, `releases/`, ignored `datasets/` and ignored local run logs. Packaging already uses a modern setuptools `src` layout and the existing namespace. A separate root `examples/` is unnecessary: small examples are installed as `xpookynet_slocc/examples/*.json`.

License and contributor/publication metadata are not inferred from a Git author or project name. License approval and authoritative citation author/affiliation metadata remain open; no LICENSE or CITATION.cff is fabricated.

## Reproduced documentation defect and workaround

The installed RC `audit --run-dir runs/A` reports absolute shard paths outside the relative root, cascading into false accounting failures. New audit examples use an absolute run path (`$PWD/...`); this is verified separately. The old frozen standalone guide is retained as historical evidence, not silently corrected. Normalizing the root in `scientific_audit.audit_dataset` is a recommended future compatibility fix, deferred because this task preserves package source and release artifacts. This does not indicate corrupted generated rows.

## Static dependency and size assessment

AST analysis of relative package imports, including imports inside functions, found no directed import-cycle pairs in the current 34 Python modules. This is a static observation, not proof about arbitrary dynamic imports. The largest modules are `targeted_generator.py` (300 lines), `dataset_pipeline.py` (229), `parquet_writer.py` (218) and `scientific_audit.py` (207). These sizes do not justify a speculative refactor; the layer/reference guides provide navigation. Runtime/test imports have been exercised by the full suite.

The only safe root-level organization change beyond README/navigation is adding `/runs/` and `/checkpoint-runs/` to `.gitignore`, covering documented small examples when executed from the checkout. Existing dataset ignores remain intact. No files were deleted or moved.
