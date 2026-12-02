#!/usr/bin/env bash
# T13/T14 demo: one shipment is received while the consumer (or the broker) is down,
# then the component comes back. The metrics CSV must show queue_ready 0 -> 1 -> 0
# (consumer mode) or rabbit_up 1 -> 0 -> 1 (broker mode).
# Usage: scripts/t14_queue_demo.sh [consumer|broker]
set -euo pipefail

MODE="${1:-consumer}"
case "$MODE" in consumer|broker) ;; *) echo "usage: $0 [consumer|broker]" >&2; exit 1;; esac

cd "$(dirname "$0")/.."
BASE="http://localhost:${NGINX_PORT:-80}"
INTERVAL="${METRICS_INTERVAL_S:-5}"
HOLD=$(( INTERVAL * 3 ))        # each state is held for >= 2 collection intervals
OUT="results/t14/$(date -u +%Y%m%dT%H%M%SZ)-$MODE"
mkdir -p "$OUT"

ts()   { date -u +%Y-%m-%dT%H:%M:%SZ; }
mark() { echo "$(ts) $1" | tee -a "$OUT/phases.txt"; }
uuid() { cat /proc/sys/kernel/random/uuid; }
post() {
  local path="$1" body="${2:-}"
  local args=(-fsS -X POST "$BASE$path" -H "Idempotency-Key: $(uuid)")
  [ -n "$body" ] && args+=(-H 'Content-Type: application/json' -d "$body")
  curl "${args[@]}"
}
sid_of() { sed -n 's/.*"shipment_id":\([0-9]*\).*/\1/p'; }

docker compose ps --status running --format '{{.Service}}' | grep -qx collector \
  || { echo "collector is not running: docker compose up -d collector" >&2; exit 1; }

START="$(ts)"
mark "baseline_start (mode=$MODE)"; sleep "$HOLD"

if [ "$MODE" = consumer ]; then
  docker compose stop consumer >/dev/null; mark "consumer_stopped"
else
  docker compose stop rabbitmq >/dev/null; mark "broker_stopped"
fi
sleep "$INTERVAL"

mark "receive_start"
SID="$(post /shipments '{"kind":"transfer","from_location_id":1,"to_location_id":4,"items":[{"book_id":1,"qty":1}]}' | sid_of)"
[ -n "$SID" ] || { echo "shipment was not created" >&2; exit 1; }
post "/shipments/$SID/dispatch" >/dev/null
post "/shipments/$SID/receive"  | tee "$OUT/receive_response.json"; echo
mark "receive_done shipment_id=$SID (HTTP 200 does not depend on the broker)"
sleep "$HOLD"

if [ "$MODE" = consumer ]; then
  docker compose start consumer >/dev/null; mark "consumer_started"
  sleep "$HOLD"
else
  docker compose start rabbitmq >/dev/null; mark "broker_started"
  sleep $(( HOLD + 40 ))      # RabbitMQ needs time to boot; publisher reconnects by itself
fi
END="$(ts)"; mark "end"

# metrics for exactly this window
awk -F, -v a="$START" -v b="$END" 'NR==1 || ($1>=a && $1<=b)' results/metrics/metrics.csv > "$OUT/metrics.csv"

# business result: one outbox row, one log row
docker exec bookflow-primary psql -U postgres -d bookflow -c \
  "SELECT (SELECT count(*) FROM shipment_outbox WHERE shipment_id=$SID) AS outbox_rows,
          (SELECT count(*) FROM shipment_outbox WHERE shipment_id=$SID AND published_at IS NOT NULL) AS published,
          (SELECT count(*) FROM shipment_event_log WHERE shipment_id=$SID) AS log_rows;" \
  | tee "$OUT/db_check.txt"

echo; echo "Saved to $OUT   (expected: outbox_rows=1, published=1, log_rows=1)"
column -s, -t "$OUT/metrics.csv" || cat "$OUT/metrics.csv"
