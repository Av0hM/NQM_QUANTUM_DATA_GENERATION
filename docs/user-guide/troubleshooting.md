# Troubleshooting

| Symptom | Check and response |
|---|---|
| Import fails | Confirm `sys.executable`, installed package and working environment. In a checkout use the documented `PYTHONPATH=src` test command; independent install checks must not use it. |
| PyArrow missing | Install the declared runtime dependency in the chosen environment. Foundation circuits may work without it, but Parquet validation cannot be claimed. |
| CLI says missing required arguments | Choose a subcommand and explicit configuration/output/run ID; run its `--help`. No implicit generation occurs. |
| Existing run/report/output | Use `resume` for the same run or a genuinely new path for a new experiment. Never delete frozen evidence to bypass collision protection. |
| Incompatible resume | Compare config hash, source digest, backend and dependency versions. Recreate the original environment or preserve the run for investigation. |
| Low disk/resource preflight | Review declared budget and actual free space; reduce the new workload or choose adequate storage. Do not disable reserve checks. |
| Near-zero invariant rejected | Read the numerical margins and certificate status. This is expected conservative behavior; do not increase tolerances to force labels. |
| Audit refuses partial classes | The current complete-release specification requires all eight targeted classes. Use `verify` for partial examples. |
| Jupyter hangs or socket error | Print `sys.executable`; run plain-Python notebook checks separately. A socket-restricted sandbox cannot validate actual kernel transport. |
| KeyboardInterrupt during imports | The process was interrupted; it is not a failed mathematical assertion. Re-run and distinguish completion from cancellation. |
| CSV row-limit failure | Select fewer same-schema shards or a larger explicit diagnostic limit ≤10,000; do not use CSV as production export. |

For suspected corruption preserve the entire run and error output, then consult [storage and recovery](../architecture/storage_and_recovery.md). Never “fix” scientific rows by clipping, normalizing, changing class labels or editing checksums.

## RC audit path limitation

Supply an absolute run directory to `audit`, for example `--run-dir "$PWD/runs/demo"`. The current RC can report false subpath/accounting failures for a relative root. `verify` supports the demonstrated relative path. This issue was reproduced during documentation checks; no package behavior or frozen evidence was changed. A future path-normalization fix requires its own reviewed source change.
