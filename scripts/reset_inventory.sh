#!/usr/bin/env bash
# Restores the initial stock before a measured run: inventory is set back to the generator
# CSV, then VACUUM + CHECKPOINT make the start state the same every time (no autovacuum or
# checkpoint landing in the middle of a run), then we wait until the replica has caught up.
# Usage: scripts/reset_inventory.sh [path/to/inventory.csv]
set -euo pipefail
cd "$(dirname "$0")/.."

CSV="${1:-${INVENTORY_CSV:-data_generation/output/inventory.csv}}"
[ -f "$CSV" ] || { echo "inventory CSV not found: $CSV" >&2; exit 1; }
if [ -n "${PSQL_CMD:-}" ]; then read -ra PSQL <<<"$PSQL_CMD"; else
  PSQL=(docker exec -i bookflow-primary psql -U postgres -d bookflow -v ON_ERROR_STOP=1)
fi

{
  echo "BEGIN;"
  echo "CREATE TEMP TABLE inv_base (location_id bigint, book_id bigint, qty integer) ON COMMIT DROP;"
  printf '%s\n' '\copy inv_base FROM STDIN WITH (FORMAT csv, HEADER true)'
  sed -e '$a\' "$CSV"          # make sure the data ends with a newline
  printf '%s\n' '\.'
  echo "UPDATE inventory i SET qty = b.qty, updated_at = now()
        FROM inv_base b
        WHERE i.location_id = b.location_id AND i.book_id = b.book_id
          AND i.qty IS DISTINCT FROM b.qty;"
  echo "COMMIT;"
} | "${PSQL[@]}"

"${PSQL[@]}" -q -c "VACUUM (ANALYZE) inventory, sales;"
"${PSQL[@]}" -q -c "CHECKPOINT;"

[ "${SKIP_REPLICA_WAIT:-0}" = "1" ] && { echo "Inventory reset (replica wait skipped)."; exit 0; }
echo "Waiting for the replica to catch up..."
for _ in $(seq 1 60); do
  lag="$("${PSQL[@]}" -qAt -c "SELECT COALESCE(pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn), -1)::bigint FROM pg_stat_replication LIMIT 1;" || echo -1)"
  if [ "${lag:-1}" = "0" ]; then echo "Inventory reset; replica lag 0."; exit 0; fi
  sleep 1
done
echo "WARNING: replica did not reach lag 0 in 60 s (last value: ${lag:-unknown})" >&2
exit 1
