"""Samples stand metrics every INTERVAL_S seconds into one CSV (T14).

Columns:
  ts_utc            sample time, UTC, second precision
  http_requests     requests that appeared in the nginx access log during the interval
  http_5xx          of them, with status 5xx
  primary_up        1 if the primary answered, 0 otherwise
  replica_state     state from pg_stat_replication ("streaming", "absent", or empty if primary is down)
  replay_lag_bytes  pg_current_wal_lsn() - replay_lsn, bytes (empty if unknown)
  rabbit_up         1 if the RabbitMQ management API answered, 0 otherwise
  queue_ready       messages ready in the queue (empty if unknown)
  queue_unacked     delivered but not acknowledged messages (empty if unknown)

An unavailable source gives its *_up flag 0 and empty measurements.
RabbitMQ refreshes its queue statistics about every 5 s, so hold each state
for at least two intervals when you read the CSV.
"""
import base64
import csv
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import psycopg

INTERVAL = float(os.getenv("INTERVAL_S", "5"))
OUT = os.getenv("OUT_CSV", "/results/metrics/metrics.csv")
NGINX_LOG = os.getenv("NGINX_LOG", "/results/nginx/access.log")
PRIMARY_URL = os.environ["PRIMARY_ADMIN_URL"]
RABBIT_API = os.getenv("RABBITMQ_API", "http://rabbitmq:15672/api").rstrip("/")
QUEUE = os.getenv("QUEUE", "shipment.received")
RABBIT_USER = os.getenv("RABBITMQ_USER", "guest")
RABBIT_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")

FIELDS = [
    "ts_utc", "http_requests", "http_5xx",
    "primary_up", "replica_state", "replay_lag_bytes",
    "rabbit_up", "queue_ready", "queue_unacked",
]
STATUS_RE = re.compile(rb" status=(\d{3}) ")


def init_log_position() -> int:
    try:
        return os.path.getsize(NGINX_LOG)   # do not count history on start
    except OSError:
        return 0


def read_http(state: dict):
    """Counts new complete log lines since the previous call."""
    try:
        size = os.path.getsize(NGINX_LOG)
    except OSError:
        return "", ""
    if size < state["pos"]:        # file was truncated by hand
        state["pos"] = 0
    with open(NGINX_LOG, "rb") as f:
        f.seek(state["pos"])
        data = f.read()
    end = data.rfind(b"\n")
    if end == -1:
        return 0, 0
    state["pos"] += end + 1
    total = errors = 0
    for m in STATUS_RE.finditer(data[: end + 1]):
        total += 1
        if m.group(1).startswith(b"5"):
            errors += 1
    return total, errors


def read_replication():
    try:
        with psycopg.connect(PRIMARY_URL, connect_timeout=3, autocommit=True) as conn:
            row = conn.execute(
                "SELECT state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)::bigint "
                "FROM pg_stat_replication ORDER BY 1 LIMIT 1"
            ).fetchone()
    except psycopg.Error:
        return 0, "", ""
    if row is None:
        return 1, "absent", ""
    return 1, row[0], "" if row[1] is None else row[1]


def read_rabbit():
    token = base64.b64encode(f"{RABBIT_USER}:{RABBIT_PASSWORD}".encode()).decode()
    req = urllib.request.Request(f"{RABBIT_API}/queues/%2F/{QUEUE}")
    req.add_header("Authorization", f"Basic {token}")
    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:        # broker is up, queue is not declared yet
            return 1, "", ""
        return 0, "", ""
    except (urllib.error.URLError, OSError, ValueError):
        return 0, "", ""
    return 1, data.get("messages_ready", ""), data.get("messages_unacknowledged", "")


def main() -> None:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    new_file = not os.path.exists(OUT) or os.path.getsize(OUT) == 0
    state = {"pos": init_log_position()}
    with open(OUT, "a", newline="") as fh:
        writer = csv.writer(fh)
        if new_file:
            writer.writerow(FIELDS)
            fh.flush()
        next_tick = time.monotonic()
        while True:
            http_total, http_5xx = read_http(state)
            primary_up, replica_state, lag = read_replication()
            rabbit_up, ready, unacked = read_rabbit()
            writer.writerow([
                datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                http_total, http_5xx, primary_up, replica_state, lag,
                rabbit_up, ready, unacked,
            ])
            fh.flush()
            next_tick += INTERVAL
            time.sleep(max(0.0, next_tick - time.monotonic()))


if __name__ == "__main__":
    main()
