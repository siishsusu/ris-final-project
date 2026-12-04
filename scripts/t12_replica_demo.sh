#!/usr/bin/env bash
# T12: the shortage report reads from the standby.
#  1) standby is in recovery
#  2) after a sale on the primary, wait for the standby to replay the sale's LSN, report -> 200
#  3) with the standby stopped: report -> 503 (report_database_unavailable), sale on primary still works
#  4) standby back: wait for lag 0, report -> 200 again
# Usage: scripts/t12_replica_demo.sh        (stack must be up: scripts/stand.sh N)
# Evidence: results/t12/<UTC timestamp>/ (log.txt + one file per HTTP response)
set -uo pipefail
cd "$(dirname "$0")/.."

BASE="${BASE_URL:-http://localhost}"
OUT="results/t12/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
P=(docker exec -i bookflow-primary psql -U postgres -d bookflow -qAt -v ON_ERROR_STOP=1)
R=(docker exec -i bookflow-replica psql -U postgres -d bookflow -qAt -v ON_ERROR_STOP=1)
FAIL=0

log()  { echo "$(date -u +%FT%TZ) $*" | tee -a "$OUT/log.txt"; }
check() { # check <description> <expected> <actual>
  if [ "$2" = "$3" ]; then log "PASS  $1 (got $3)"; else log "FAIL  $1 (expected $2, got $3)"; FAIL=1; fi
}
http() { # http <name> <method> <path> [json-body]  -> prints HTTP code, saves body to $OUT/<name>.json
  local name="$1" method="$2" path="$3" body="${4:-}"
  local args=(-sS --max-time 40 -o "$OUT/$name.json" -w '%{http_code}' -X "$method" "$BASE$path")
  [ "$method" = POST ] && args+=(-H "Idempotency-Key: $(cat /proc/sys/kernel/random/uuid)" -H 'Content-Type: application/json' -d "$body")
  curl "${args[@]}" || echo 000
}
wait_replay() { # wait until the standby replayed LSN $1 (max 60 s)
  for _ in $(seq 1 60); do
    ok="$("${R[@]}" -c "SELECT pg_last_wal_replay_lsn() >= '$1'::pg_lsn;" 2>/dev/null || echo f)"
    [ "$ok" = t ] && return 0; sleep 1
  done; return 1
}

# a store/book pair with enough stock for two single-unit sales
PAIR="$("${P[@]}" -c "SELECT i.location_id||' '||i.book_id FROM inventory i JOIN locations l ON l.id=i.location_id WHERE l.kind='store' AND i.qty>=5 ORDER BY i.location_id,i.book_id LIMIT 1;")"
read -r STORE BOOK <<<"$PAIR"
[ -n "${STORE:-}" ] || { log "no store/book pair with qty>=5 found"; exit 1; }
log "using store=$STORE book=$BOOK"

log "--- step 1: standby is in recovery"
check "pg_is_in_recovery() on standby" t "$("${R[@]}" -c 'SELECT pg_is_in_recovery();')"

log "--- step 2: sale on primary, wait for replay, report"
before="$("${R[@]}" -c "SELECT qty FROM inventory WHERE location_id=$STORE AND book_id=$BOOK;")"
code="$(http sale1 POST /sales "{\"store_id\":$STORE,\"book_id\":$BOOK,\"qty\":1}")"
check "POST /sales" 201 "$code"
lsn="$("${P[@]}" -c 'SELECT pg_current_wal_lsn();')"
log "control LSN after commit: $lsn"
if wait_replay "$lsn"; then log "PASS  standby replayed $lsn"; else log "FAIL  standby did not replay $lsn in 60 s"; FAIL=1; fi
after="$("${R[@]}" -c "SELECT qty FROM inventory WHERE location_id=$STORE AND book_id=$BOOK;")"
check "stock on standby decreased by 1 (was $before)" "$((before-1))" "$after"
check "GET /reports/shortages" 200 "$(http report_ok1 GET /reports/shortages)"

log "--- step 3: standby stopped"
docker compose stop postgres-replica >/dev/null 2>&1 && log "standby stopped"
check "GET /reports/shortages without standby" 503 "$(http report_down GET /reports/shortages)"
grep -q report_database_unavailable "$OUT/report_down.json" \
  && log "PASS  error.code=report_database_unavailable" || { log "FAIL  error.code missing: $(cat "$OUT/report_down.json")"; FAIL=1; }
check "POST /sales while standby is down" 201 "$(http sale2 POST /sales "{\"store_id\":$STORE,\"book_id\":$BOOK,\"qty\":1}")"

log "--- step 4: standby back"
docker compose start postgres-replica >/dev/null 2>&1 && log "standby started"
for _ in $(seq 1 60); do
  lag="$("${P[@]}" -c "SELECT COALESCE(pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn), -1)::bigint FROM pg_stat_replication LIMIT 1;" 2>/dev/null || echo -1)"
  [ "$lag" = 0 ] && break; sleep 2
done
check "replica lag after restart" 0 "${lag:--1}"
check "GET /reports/shortages after standby is back" 200 "$(http report_ok2 GET /reports/shortages)"

[ "$FAIL" = 0 ] && log "T12 RESULT: PASS" || log "T12 RESULT: FAIL"
exit "$FAIL"
