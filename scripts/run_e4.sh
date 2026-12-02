#!/usr/bin/env bash
# E4: stepped arrival rate with a FIXED number of API instances, cache off.
# Usage: [INSTANCES=3] [STEPS=600,800,1000,1200,1400] [STEP_S=60] [REPEATS=2] \
#        [POOL_TOTAL=12] [RECONCILE_CMD='...'] scripts/run_e4.sh
# The second repeat confirms the first unstable step (experiments.md).
set -euo pipefail
cd "$(dirname "$0")/.."

N="${INSTANCES:-3}"
STEPS="${STEPS:-600,800,1000,1200,1400}"
STEP_S="${STEP_S:-60}"
REPEATS="${REPEATS:-2}"
export CACHE=off
export SEED_OFFSET=4000      # never replays the sale pairs used by E1

scripts/stand.sh "$N"
for rep in $(seq 1 "$REPEATS"); do
  echo "=== E4 repeat $rep: ${N} instance(s), steps $STEPS (${STEP_S} s each) ==="
  scripts/reset_inventory.sh
  sleep 10
  scripts/run_k6.sh e4 "${N}inst" "$rep" mixed_steps.js "STEPS=$STEPS" "STEP_S=$STEP_S"
  out="results/e4/${N}inst/$rep"
  if [ -n "${RECONCILE_CMD:-}" ]; then
    bash -c "$RECONCILE_CMD" 2>&1 | tee "$out/reconcile.txt" || echo "RECONCILE FAILED for $out" | tee -a "$out/reconcile.txt"
  else
    echo "RECONCILE_CMD not set: stock reconciliation skipped for $out"
  fi
  sleep 20
done

python3 scripts/summarize_e4.py "results/e4/${N}inst" "$STEP_S"
