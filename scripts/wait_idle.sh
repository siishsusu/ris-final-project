#!/usr/bin/env bash
# Waits until the 1-minute load average drops below MAX_LOAD (default: half of the cores)
# so that a run does not start while the host is still busy with the previous one.
# Usage: scripts/wait_idle.sh [MAX_LOAD] [TIMEOUT_S]      (default timeout 300 s)
set -euo pipefail

MAX_LOAD="${1:-$(( $(nproc) / 2 ))}"
TIMEOUT="${2:-300}"
waited=0
while true; do
  load="$(cut -d' ' -f1 /proc/loadavg)"
  if awk -v l="$load" -v m="$MAX_LOAD" 'BEGIN{exit !(l < m)}'; then
    echo "Host is idle enough: load1=$load < $MAX_LOAD"
    exit 0
  fi
  if [ "$waited" -ge "$TIMEOUT" ]; then
    echo "WARNING: load1=$load is still >= $MAX_LOAD after ${TIMEOUT}s; starting anyway" >&2
    exit 0
  fi
  echo "Waiting for the host to calm down: load1=$load (need < $MAX_LOAD), waited ${waited}s"
  sleep 15
  waited=$((waited + 15))
done
