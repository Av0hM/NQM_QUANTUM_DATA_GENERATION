#!/usr/bin/env bash
set -u

CONFIG="configs/slocc_cli_release_candidate.json"
OUTPUT="results_21-11-2026"
RUN_ID="slocc_candidate_2026-11-21"
LOG_DIR="$OUTPUT/logs"

mkdir -p "$LOG_DIR"

echo "===== XPOOKYNET OVERNIGHT RUN ====="
date

echo "[1/2] Starting dry run..."

if xpookynet-slocc generate \
    --config "$CONFIG" \
    --output-dir "$OUTPUT" \
    --run-id "$RUN_ID" \
    --dry-run \
    > "$LOG_DIR/dry_run.log" 2>&1
then
    echo "Dry run PASSED."
else
    echo "Dry run FAILED. Generation will not start."
    cat "$LOG_DIR/dry_run.log"
    exit 1
fi

echo "[2/2] Starting actual generation..."

if xpookynet-slocc generate \
    --config "$CONFIG" \
    --output-dir "$OUTPUT" \
    --run-id "$RUN_ID" \
    > "$LOG_DIR/generation.log" 2>&1
then
    echo "Generation completed."
else
    echo "Generation stopped or failed."
    tail -n 100 "$LOG_DIR/generation.log"
    exit 1
fi

echo "===== RUN FINISHED ====="
date
