#!/usr/bin/env bash
# Usage: scripts/stand.sh <1|2|3>
# Starts N API instances behind nginx with the SAME total DB connection budget (E1).
# POOL_TOTAL (default 12) is split evenly: 12 -> 12 / 6 / 4 per instance.
set -euo pipefail

N="${1:-}"
case "$N" in 1|2|3) ;; *) echo "usage: $0 <1|2|3>" >&2; exit 1;; esac

cd "$(dirname "$0")/.."
mkdir -p results/nginx
export API_INSTANCES="$N"
export DB_POOL_MAX=$(( ${POOL_TOTAL:-12} / N ))
PORT="${NGINX_PORT:-80}"

want=(api1); [ "$N" -ge 2 ] && want+=(api2); [ "$N" -ge 3 ] && want+=(api3)

# stop instances that must not receive traffic in this mode
for s in api2 api3; do
  case " ${want[*]} " in *" $s "*) ;; *) docker compose --profile scale stop "$s" >/dev/null 2>&1 || true;; esac
done

docker compose --profile scale up -d --build --wait --remove-orphans "${want[@]}"
docker compose --profile scale up -d --force-recreate nginx
docker compose --profile scale up -d --wait rabbitmq publisher consumer collector

echo "Waiting for http://localhost:${PORT}/health ..."
for _ in $(seq 1 30); do
  if curl -fsS "http://localhost:${PORT}/health" >/dev/null 2>&1; then
    echo "OK: ${N} API instance(s), pool per instance = ${DB_POOL_MAX}, entry point http://localhost:${PORT}"
    exit 0
  fi
  sleep 1
done
echo "nginx did not become ready; see: docker compose logs nginx" >&2
exit 1
