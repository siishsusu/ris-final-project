// E2 з нерівномірним попитом: ID з розподілом Ципфа (ZIPF_S), ID_POOL книг.
import http from 'k6/http';
import { Counter } from 'k6/metrics';
import { vuBudget } from './lib.js';

const RATE = Number(__ENV.RATE || 800), N = Number(__ENV.ID_POOL || 5000), S = Number(__ENV.ZIPF_S || 1.0);
const WARMUP_S = Number(__ENV.WARMUP_S || 30), MEASURE_S = Number(__ENV.MEASURE_S || 60);
const BASE = __ENV.BASE_URL || 'http://localhost';
const bad = new Counter('read_not_200');
const cum = []; let tot = 0;
for (let i = 1; i <= N; i++) { tot += 1 / Math.pow(i, S); cum.push(tot); }
function pick() {
  const x = Math.random() * tot; let lo = 0, hi = N - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (cum[mid] < x) lo = mid + 1; else hi = mid; }
  return lo + 1;
}
const phase = (name, startS, durS) => ({
  executor: 'constant-arrival-rate', rate: RATE, timeUnit: '1s', duration: `${durS}s`, startTime: `${startS}s`,
  exec: 'run', tags: { phase: name }, ...vuBudget(RATE),
});
export const options = {
  scenarios: { warmup: phase('warmup', 0, WARMUP_S), measure: phase('measure', WARMUP_S, MEASURE_S) },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  thresholds: {
    'http_req_duration{phase:measure,op:read}': ['max>=0'], 'http_reqs{phase:measure}': ['count>=0'],
    'dropped_iterations{phase:measure}': ['count>=0'], 'read_not_200{phase:measure}': ['count>=0'],
  },
};
export function run() {
  const res = http.get(`${BASE}/books/${pick()}/availability`, { tags: { op: 'read' } });
  if (res.status !== 200) bad.add(1);
}
