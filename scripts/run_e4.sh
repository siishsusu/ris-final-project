#!/usr/bin/env bash
# E4: stepped arrival rate with a FIXED number of API instances, cache off.
# Usage: [INSTANCES=3] [STEPS=600,800,1000,1200,1400] [STEP_S=60] [WARMUP_S=30] [COOLDOWN_S=30] [REPEATS=2] \
#        [POOL_TOTAL=12] [RECONCILE_CMD='...'] scripts/run_e4.sh
# The second repeat confirms the first unstable step (experiments.md).
set -euo pipefail
cd "$(dirname "$0")/.."

N="${INSTANCES:-3}"
STEPS="${STEPS:-600,800,1000,1200,1400}"
STEP_S="${STEP_S:-60}"
WARMUP_S="${WARMUP_S:-30}"
COOLDOWN_S="${COOLDOWN_S:-30}"
REPEATS="${REPEATS:-2}"
if ls "results/e4/${N}inst"/*/summary.json >/dev/null 2>&1 && [ "${OVERWRITE:-0}" != "1" ]; then
  echo "ERROR: results/e4/${N}inst already contains runs and would be overwritten or mixed." >&2
  echo "Keep them first, e.g.: mv results/e4 results/e4_N   (or set OVERWRITE=1)" >&2
  exit 1
fi
export CACHE=off
export SEED_OFFSET=4000      # never replays the sale pairs used by E1

apis=(api1); [ "$N" -ge 2 ] && apis+=(api2); [ "$N" -ge 3 ] && apis+=(api3)

# Cold start for every repeat: queues, connection pools and keep-alive connections left
# by a heavily overloaded step must not leak into the next repeat.
restart_stack() {
  docker compose --profile scale restart "${apis[@]}" >/dev/null
  docker compose --profile scale up -d --wait "${apis[@]}" >/dev/null
  docker compose --profile scale restart nginx >/dev/null   # nginx resolves upstream addresses at start
}

scripts/stand.sh "$N"
for rep in $(seq 1 "$REPEATS"); do
  echo "=== E4 repeat $rep: ${N} instance(s), steps $STEPS (${STEP_S} s each) ==="
  if [ "$rep" -gt 1 ]; then restart_stack; fi
  scripts/reset_inventory.sh
  sleep 10
  scripts/wait_idle.sh
  scripts/run_k6.sh e4 "${N}inst" "$rep" mixed_steps.js "STEPS=$STEPS" "STEP_S=$STEP_S" "WARMUP_S=$WARMUP_S" "COOLDOWN_S=$COOLDOWN_S"
  out="results/e4/${N}inst/$rep"
  if [ -n "${RECONCILE_CMD:-}" ]; then
    bash -c "$RECONCILE_CMD" 2>&1 | tee "$out/reconcile.txt" || echo "RECONCILE FAILED for $out" | tee -a "$out/reconcile.txt"
  else
    scripts/reconcile.sh "$out" 2>&1 | tee "$out/reconcile.txt" || echo "RECONCILE FAILED for $out" | tee -a "$out/reconcile.txt"
  fi
  sleep 20
done

python3 scripts/summarize_e4.py "results/e4/${N}inst" "$STEP_S" \
  || echo "Summary failed, but the results are saved. Run by hand from the project root: python3 scripts/summarize_e4.py results/e4/${N}inst $STEP_S"
