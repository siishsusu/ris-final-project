#!/usr/bin/env bash
# Usage: scripts/run_k6.sh <experiment> <config> <repeat> <script.js> [KEY=VALUE ...]
# Example: scripts/run_k6.sh e1 3inst 1 mixed_fixed.js RATE=100
# Output:  results/<experiment>/<config>/<repeat>/
# SEED = repeat number, so every configuration gets the same request sequence in repeat N.
set -euo pipefail

if [ "$#" -lt 4 ]; then
  echo "usage: $0 <experiment> <config> <repeat> <script.js> [KEY=VALUE ...]" >&2; exit 1
fi
EXP="$1"; CFG="$2"; REP="$3"; SCRIPT="$4"; shift 4

cd "$(dirname "$0")/.."
OUT="results/$EXP/$CFG/$REP"
if [ -e "$OUT/summary.json" ] && [ "${OVERWRITE:-0}" != "1" ]; then
  echo "ERROR: $OUT already has results. Move the old directory first (mv results/$EXP results/${EXP}_old) or set OVERWRITE=1." >&2
  exit 1
fi
mkdir -p "$OUT" results/nginx

ENVARGS=(-e "SEED=$((REP + ${SEED_OFFSET:-0}))")
for kv in "$@"; do ENVARGS+=(-e "$kv"); done

# --- conditions of the run ---
{
  echo "date_utc=$(date -u +%FT%TZ)"
  echo "commit=$(git rev-parse HEAD 2>/dev/null || echo unknown)"
  echo "experiment=$EXP config=$CFG repeat=$REP script=$SCRIPT"
  echo "k6_args=${ENVARGS[*]}"
  echo "api_containers=$(docker ps --filter name=bookflow-api --format '{{.Names}}' | sort | tr '\n' ' ')"
  echo "pool_per_instance=$(docker inspect bookflow-api1 --format '{{range .Config.Env}}{{println .}}{{end}}' | grep '^DB_POOL_MAX=' || echo DB_POOL_MAX=unset)"
  echo "redis_url=$(docker inspect bookflow-api1 --format '{{range .Config.Env}}{{println .}}{{end}}' | grep '^REDIS_URL=' || echo REDIS_URL=unset)   # empty value = cache OFF"
  echo "cache_ttl=$(docker inspect bookflow-api1 --format '{{range .Config.Env}}{{println .}}{{end}}' | grep '^AVAILABILITY_CACHE_TTL_SECONDS=' || echo unset)"
  echo "host_load1_at_start=$(cut -d' ' -f1 /proc/loadavg)"
  echo "cpu_count=$(nproc)"
  echo "mem_mb=$(free -m | awk '/Mem:/{print $2}')"
} > "$OUT/meta.txt"

touch results/nginx/access.log
LOG_START=$(stat -c %s results/nginx/access.log)   # this run = bytes appended after this point
T_START=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# --- host and container load during the run (explains runs hit by something outside the app) ---
STATS_PID=""
if [ "${STATS:-1}" = "1" ]; then
  (
    while true; do
      ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      echo "$ts,host-loadavg1,$(cut -d' ' -f1 /proc/loadavg),"
      docker stats --no-stream --format "$ts,{{.Name}},{{.CPUPerc}},{{.MemUsage}}" 2>/dev/null
      sleep 2
    done
  ) > "$OUT/docker_stats.csv" 2>/dev/null &
  STATS_PID=$!
  trap '[ -n "$STATS_PID" ] && kill "$STATS_PID" 2>/dev/null || true' EXIT
fi

# --- run k6: local binary if present, otherwise the official image on the compose network ---
if command -v k6 >/dev/null 2>&1; then
  echo "k6 location=host" >> "$OUT/meta.txt"
  k6 run "${ENVARGS[@]}" -e "BASE_URL=${BASE_URL:-http://localhost:${NGINX_PORT:-80}}" \
     --summary-export "$OUT/summary.json" "loadtest/$SCRIPT" 2>&1 | tee "$OUT/k6.log"
else
  NET="$(docker inspect bookflow-nginx --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}}{{end}}')"
  echo "k6 location=docker($NET)" >> "$OUT/meta.txt"
  docker run --rm -i --user "$(id -u):$(id -g)" --network "$NET" \
    -v "$PWD/loadtest:/loadtest:ro" -v "$PWD/$OUT:/out" grafana/k6 run \
    "${ENVARGS[@]}" -e "BASE_URL=http://nginx" \
    --summary-export /out/summary.json "/loadtest/$SCRIPT" 2>&1 | tee "$OUT/k6.log"
fi

[ -n "$STATS_PID" ] && { kill "$STATS_PID" 2>/dev/null || true; wait "$STATS_PID" 2>/dev/null || true; }

# --- evidence from nginx ---
sleep 2   # nginx flushes its buffered access log every second
T_END=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "date_end_utc=$T_END" >> "$OUT/meta.txt"
tail -c +$((LOG_START + 1)) results/nginx/access.log > "$OUT/nginx_access.log"
if [ -f results/metrics/metrics.csv ]; then
  awk -F, -v a="$T_START" -v b="$T_END" 'NR==1 || ($1>=a && $1<=b)' results/metrics/metrics.csv > "$OUT/metrics.csv"
fi
scripts/upstream_stats.sh "$OUT/nginx_access.log" > "$OUT/upstream.txt"
awk '{for(i=1;i<=NF;i++) if($i ~ /^status=/) c[$i]++} END{for(k in c) print c[k], k}' \
    "$OUT/nginx_access.log" | sort -rn > "$OUT/status_codes.txt"

echo "Saved to $OUT"
echo "--- requests per upstream ---"; cat "$OUT/upstream.txt"
echo "--- status codes ---";          cat "$OUT/status_codes.txt"
echo "Next: run the stock reconciliation (У1) and save its output into $OUT/reconcile.txt"