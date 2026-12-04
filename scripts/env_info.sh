#!/usr/bin/env bash
# Writes component versions and host resources to results/environment.txt (report: "умови стенда").
# Run it while the stack is up:  scripts/stand.sh 3 && scripts/env_info.sh
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p results
OUT=results/environment.txt
x() { "$@" 2>&1 | head -${LINES_MAX:-3}; }
{
  echo "date_utc=$(date -u +%FT%TZ)"
  echo "git_commit=$(git rev-parse HEAD 2>/dev/null || echo unknown)"
  echo "git_tag=$(git describe --tags --exact-match 2>/dev/null || echo none)"
  echo; echo "## Host"
  echo "kernel=$(uname -r)"
  grep -qi microsoft /proc/version 2>/dev/null && echo "wsl=yes (Docker runs inside the WSL2 VM)" || echo "wsl=no"
  echo "cpu_model=$(lscpu | sed -n 's/^Model name:[[:space:]]*//p' | head -1)"
  echo "cpu_cores_visible=$(nproc)"
  echo "memory_mb=$(free -m | awk '/Mem:/{print $2}')"
  echo "project_path=$PWD"
  echo; echo "## Docker"
  echo "docker=$(docker version --format '{{.Server.Version}}' 2>/dev/null)"
  echo "compose=$(docker compose version --short 2>/dev/null)"
  echo; echo "## Components"
  echo "postgres=$(docker exec bookflow-primary postgres --version 2>/dev/null)"
  echo "nginx=$(docker exec bookflow-nginx nginx -v 2>&1)"
  echo "rabbitmq=$(docker exec bookflow-rabbitmq rabbitmqctl version 2>/dev/null | tail -1)"
  echo "redis=$(docker exec bookflow-redis redis-server --version 2>/dev/null)"
  echo "python=$(docker exec bookflow-api1 python --version 2>&1)"
  docker exec bookflow-api1 pip list 2>/dev/null | grep -i -E "^(fastapi|uvicorn|psycopg|psycopg-pool|pika|redis) " | sed 's/  */=/' | sed 's/^/pkg:/'
  if command -v k6 >/dev/null 2>&1; then echo "k6=$(k6 version)"; else echo "k6=$(docker run --rm grafana/k6 version 2>/dev/null) (docker image grafana/k6)"; fi
  echo; echo "## Stand configuration (from compose)"
  docker compose --profile scale config 2>/dev/null | grep -E "^\s+(DB_POOL_MAX|REDIS_URL|AVAILABILITY_CACHE_TTL_SECONDS):" 
  echo; echo "## Running containers"
  docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}' | sort
} > "$OUT"
cat "$OUT"
