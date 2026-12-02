#!/usr/bin/env bash
# Counts requests per upstream address in the nginx access log.
# Usage: scripts/upstream_stats.sh [logfile]
LOG="${1:-$(dirname "$0")/../results/nginx/access.log}"
awk '{for(i=1;i<=NF;i++) if($i ~ /^upstream=/) c[$i]++} END{for(k in c) print c[k], k}' "$LOG" | sort -rn
