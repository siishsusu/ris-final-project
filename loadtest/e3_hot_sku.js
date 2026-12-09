// E3: concurrent sales of one book (docs/experiments.md). One file, three parts:
//   PART=A  correctness: N concurrent 1-unit sales with DIFFERENT keys on one store/book pair
//   PART=B  idempotency: COPIES concurrent copies of ONE request with the SAME key
//   PART=C  latency under contention: MODE=spread (many pairs) or MODE=hot (one pair), same RATE
// Run through scripts/run_k6.sh so that the console lines "E3 part=..." end up in k6.log.
//   scripts/run_k6.sh e3 A_correctness 1 e3_hot_sku.js PART=A N=100 STORE_ID=4 BOOK_ID=1
import exec from 'k6/execution';
import { uuid, postJson, sell, vuBudget } from './lib.js';

const PART = (__ENV.PART || '').toUpperCase();
const STORE_ID = Number(__ENV.STORE_ID || 4);
const BOOK_ID = Number(__ENV.BOOK_ID || 1);
const N = Number(__ENV.N || 100);
const COPIES = Number(__ENV.COPIES || 20);
const MODE = __ENV.MODE || 'spread';
const RATE = Number(__ENV.RATE || 200);
const WARMUP_S = Number(__ENV.WARMUP_S || 30);
const MEASURE_S = Number(__ENV.MEASURE_S || 60);
const BOOK_COUNT = Number(__ENV.BOOK_COUNT || 20000);
const STORE_IDS = (__ENV.STORE_IDS || '4,5,6,7,8,9,10').split(',').map(Number);

// all VUs start together: one iteration per VU = N truly concurrent requests
const burst = (vus, fn) => ({ executor: 'per-vu-iterations', vus, iterations: 1, maxDuration: '60s', exec: fn });
const phase = (name, startS, durS) => ({
  executor: 'constant-arrival-rate', rate: RATE, timeUnit: '1s',
  duration: `${durS}s`, startTime: `${startS}s`, exec: 'partC',
  tags: { phase: name }, ...vuBudget(RATE),
});

let scenarios;
if (PART === 'A') scenarios = { burst: burst(N, 'partA') };
else if (PART === 'B') scenarios = { burst: burst(COPIES, 'partB') };
else if (PART === 'C') scenarios = { warmup: phase('warmup', 0, WARMUP_S), measure: phase('measure', WARMUP_S, MEASURE_S) };
else throw new Error('set PART=A, B or C');

export const options = {
  scenarios,
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  // "always true" thresholds only make k6 report these tagged sub-metrics (as in E1)
  thresholds: PART !== 'C' ? {} : {
    'http_req_duration{phase:measure,op:sale}': ['max>=0'],
    'http_reqs{phase:measure}': ['count>=0'],
    'dropped_iterations{phase:measure}': ['count>=0'],
    'bf_ok{phase:measure}': ['count>=0'],
    'bf_expected_409{phase:measure}': ['count>=0'],
    'bf_unexpected_4xx{phase:measure}': ['count>=0'],
    'bf_5xx{phase:measure}': ['count>=0'],
    'bf_transport_err{phase:measure}': ['count>=0'],
  },
};

function field(res, path) {
  try {
    const v = res.json(path);
    return v === undefined || v === null ? '-' : v;
  } catch (e) {
    return '-';
  }
}

export function setup() {
  return { key: uuid() };          // the single key shared by all copies in part B
}

export function partA() {
  const res = sell(STORE_ID, BOOK_ID, 1);                    // new UUID per request
  console.log(`E3 part=A status=${res.status} sale_id=${field(res, 'sale_id')} code=${field(res, 'error.code')}`);
}

export function partB(data) {
  const res = postJson('/sales', { store_id: STORE_ID, book_id: BOOK_ID, qty: 1 }, data.key, 'sale');
  console.log(`E3 part=B status=${res.status} sale_id=${field(res, 'sale_id')} code=${field(res, 'error.code')}`);
}

export function partC() {
  if (MODE === 'hot') {
    sell(STORE_ID, BOOK_ID, 1);                              // every sale hits the same inventory row
    return;
  }
  // spread: walk through distinct store/book pairs; warm-up and measurement do not overlap
  const n = exec.scenario.iterationInTest + (exec.scenario.name === 'measure' ? RATE * WARMUP_S : 0);
  sell(STORE_IDS[n % STORE_IDS.length], (Math.floor(n / STORE_IDS.length) % BOOK_COUNT) + 1, 1);
}
