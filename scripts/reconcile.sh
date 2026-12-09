#!/usr/bin/env bash
# Stock reconciliation after an E1/E4 run (experiments.md, "Перевірка залишків").
# Usage: scripts/reconcile.sh results/<exp>/<config>/<repeat>
#
# Valid because the runners restore inventory from the generator CSV right before the
# run and the mix contains only sales. For every (location, book) pair:
#       inventory.qty  ==  CSV qty  -  units sold since the run started
# It also checks that no stock is negative and that the number of sale rows matches the
# HTTP 201 responses seen by nginx. A request whose response was lost (499/5xx/timeout)
# may still have been committed, so rows may exceed the 201 count by at most the number
# of such requests - that is the "committed, response lost" case from the methodology.
set -euo pipefail
cd "$(dirname "$0")/.."

RUN="${1:?usage: $0 <run directory>}"
CSV="${INVENTORY_CSV:-data_generation/output/inventory.csv}"
[ -f "$RUN/meta.txt" ] && [ -f "$RUN/nginx_access.log" ] || { echo "missing meta.txt or nginx_access.log in $RUN" >&2; exit 2; }
[ -f "$CSV" ] || { echo "inventory CSV not found: $CSV" >&2; exit 2; }
if [ -n "${PSQL_CMD:-}" ]; then read -ra PSQL <<<"$PSQL_CMD"; else
  PSQL=(docker exec -i bookflow-primary psql -U postgres -d bookflow -v ON_ERROR_STOP=1)
fi

START="$(sed -n 's/^date_utc=//p' "$RUN/meta.txt" | head -1)"
END="$(sed -n 's/^date_end_utc=//p' "$RUN/meta.txt" | head -1)"
[ -n "$START" ] || { echo "date_utc not found in $RUN/meta.txt" >&2; exit 2; }

ok201=$(grep -c "method=POST uri=/sales status=201" "$RUN/nginx_access.log" || true)
uncertain=$(grep "method=POST uri=/sales" "$RUN/nginx_access.log" | grep -c -E "status=(499|5[0-9][0-9]) " || true)

result="$(
  {
    echo "SET max_parallel_workers_per_gather = 0;"
    echo "CREATE TEMP TABLE inv_base (location_id bigint, book_id bigint, qty integer);"
    printf '%s\n' '\copy inv_base FROM STDIN WITH (FORMAT csv, HEADER true)'
    sed -e '$a\' "$CSV"
    printf '%s\n' '\.'
    cat <<SQL
CREATE TEMP TABLE sold AS
  SELECT location_id, book_id, SUM(quantity)::int AS q
  FROM sales WHERE created_at >= '$START'::timestamptz GROUP BY 1, 2;
SELECT 'window_rows=' || COUNT(*) FROM sales WHERE created_at >= '$START'::timestamptz;
SELECT 'window_units=' || COALESCE(SUM(quantity), 0) FROM sales WHERE created_at >= '$START'::timestamptz;
SELECT 'pair_mismatches=' || COUNT(*)
  FROM inv_base b
  LEFT JOIN inventory i USING (location_id, book_id)
  LEFT JOIN sold s USING (location_id, book_id)
  WHERE i.qty IS DISTINCT FROM b.qty - COALESCE(s.q, 0);
SELECT 'extra_pairs=' || COUNT(*)
  FROM inventory i LEFT JOIN inv_base b USING (location_id, book_id) WHERE b.qty IS NULL;
SELECT 'negative_qty=' || COUNT(*) FROM inventory WHERE qty < 0;
SQL
    if [ -n "$END" ]; then
      echo "SELECT 'later_rows=' || COUNT(*) FROM sales WHERE created_at > '$END'::timestamptz + interval '5 seconds';"
    fi
  } | "${PSQL[@]}" -qAt
)"

get() { echo "$result" | sed -n "s/^$1=//p"; }
rows=$(get window_rows); mism=$(get pair_mismatches); extra=$(get extra_pairs); neg=$(get negative_qty)
later=$(get later_rows); later=${later:-0}
if [ "$later" -gt 0 ]; then
  echo "ERROR: $later sale(s) were created after this run ended (a later run?)." >&2
  echo "The stock is restored before every run, so the check is valid only right after the run it belongs to." >&2
  echo "Run scripts/reconcile.sh immediately after scripts/run_k6.sh, before the next reset." >&2
  exit 2
fi
diff=$(( rows - ok201 ))

echo "run:                 $RUN"
echo "run started (UTC):   $START"
echo "sales rows in DB:    $rows   (units: $(get window_units))"
echo "HTTP 201 in nginx:   $ok201"
echo "responses of uncertain outcome (499/5xx): $uncertain"
echo "pairs where inventory != CSV - sold: $mism"
echo "inventory pairs absent from CSV:     $extra"
echo "negative stock rows:                 $neg"

fail=0
[ "$mism" = "0" ] || { echo "FAIL: stock does not match the sold quantity"; fail=1; }
[ "$extra" = "0" ] || { echo "FAIL: inventory has pairs that are not in the CSV"; fail=1; }
[ "$neg" = "0" ]   || { echo "FAIL: negative stock"; fail=1; }
if [ "$diff" -lt 0 ]; then echo "FAIL: fewer sale rows ($rows) than HTTP 201 responses ($ok201): a success was reported but not stored"; fail=1
elif [ "$diff" -gt "$uncertain" ]; then echo "FAIL: $diff more rows than 201 responses but only $uncertain uncertain responses"; fail=1
elif [ "$diff" -gt 0 ]; then echo "NOTE: $diff sale(s) committed although the client did not see 201 (lost response)"; fi
[ "$fail" = 0 ] && echo "PASS: stock reconciles" || exit 1