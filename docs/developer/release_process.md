# Release process and approval boundary

The current software version remains **1.0.0rc1**. The frozen [release assessment](../standalone/release_decision.json) and [validation report](../standalone/release_validation.json) report technical PASS and scientific WARN, with final release, production and public publication not authorized.

A future release maintainer should first freeze source/configuration/environment and establish a clean baseline. Build wheel and sdist with the declared setuptools backend; inspect contents for datasets, caches, environments, machine paths and secrets. Install the wheel in a separate environment outside the source tree, verify import provenance, run CLI/scientific/storage regressions and bounded uninterrupted/interrupted/fresh comparisons. Execute notebook cells and separately report actual-kernel transport. Record dependency-resolution limitations instead of calling an offline copied environment an online clean install.

Generate an artifact SHA256 manifest only after documentation/evidence is final. Do not rebuild `releases/1.0.0rc1/` in place: its existing checksums are frozen. Updated documentation in this checkout is additive and is not retroactively part of those artifact bytes. A changed package-source digest may prevent resuming older runs even when a refactor appears behavior-preserving.

Finalization requires explicit approval of near-neighbor retention/evaluation, restricted family coverage, approximate duplicate search, metadata feature separation and production-scale uncertainty, plus license/publication decisions. A technical test suite cannot manufacture that approval. Do not create a final tag, promote to 1.0.0, upload to PyPI or launch production from a documentation change.

The repository now has Git commit `ee25edc`; historical build reports' missing-Git note reflects their original context. Preserve both facts rather than editing frozen provenance.
