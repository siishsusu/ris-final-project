#!/usr/bin/env bash
# E1: 1, 2 and 3 API instances at the SAME arrival rate, cache OFF, same total pool budget.
# Usage: RATE=400 [REPEATS=3] [CONFIGS="1 2 3"] [POOL_TOTAL=12] [RECONCILE_CMD='...'] scripts/run_e1.sh
# Before every run the stock is restored (scripts/reset_inventory.sh). Seeds differ per RATE.
# Order alternates between repeats (1 2 3 / 3 2 1 / 1 2 3) so slow drift of the host
# does not always hit the same configuration.
set -euo pipefail
cd "$(dirname "$0")/.."

RATE="${RATE:?set RATE, e.g. RATE=100}"
REPEATS="${REPEATS:-3}"
export CACHE=off
export SEED_OFFSET="$RATE"   # a different RATE never replays the same sale pairs
CONFIGS="${CONFIGS:-1 2 3}"

for rep in $(seq 1 "$REPEATS"); do
  if (( rep % 2 == 1 )); then order="$CONFIGS"; else order="$(echo "$CONFIGS" | tr ' ' '\n' | tac | tr '\n' ' ')"; fi
  for n in $order; do
    echo "=== E1 repeat $rep: $n instance(s), RATE=$RATE ==="
    scripts/stand.sh "$n"
    scripts/reset_inventory.sh
    sleep 10   # let pools and nginx connections settle
    scripts/wait_idle.sh
    scripts/run_k6.sh e1 "${n}inst" "$rep" mixed_fixed.js "RATE=$RATE"
    out="results/e1/${n}inst/$rep"
    if [ -n "${RECONCILE_CMD:-}" ]; then
      bash -c "$RECONCILE_CMD" 2>&1 | tee "$out/reconcile.txt" || echo "RECONCILE FAILED for $out" | tee -a "$out/reconcile.txt"
    else
      scripts/reconcile.sh "$out" 2>&1 | tee "$out/reconcile.txt" || echo "RECONCILE FAILED for $out" | tee -a "$out/reconcile.txt"
    fi
    sleep 15   # replication and queues drain before the next run
  done
done

python3 scripts/summarize_e1.py \
  || echo "Summary failed, but the results are saved. Run by hand from the project root: python3 scripts/summarize_e1.py"
