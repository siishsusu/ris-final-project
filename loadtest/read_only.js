// E2 (owner У2): availability reads only, repeated IDs, fixed rate.
//   k6 run -e RATE=200 -e ID_POOL=200 loadtest/read_only.js
import { readOnlyIteration, vuBudget } from './lib.js';

const RATE = Number(__ENV.RATE || 200);
const WARMUP_S = Number(__ENV.WARMUP_S || 30);
const MEASURE_S = Number(__ENV.MEASURE_S || 60);

const phase = (name, startS, durS) => ({
  executor: 'constant-arrival-rate', rate: RATE, timeUnit: '1s',
  duration: `${durS}s`, startTime: `${startS}s`, exec: 'run',
  tags: { phase: name }, ...vuBudget(RATE),
});

export const options = {
  scenarios: { warmup: phase('warmup', 0, WARMUP_S), measure: phase('measure', WARMUP_S, MEASURE_S) },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  thresholds: {
    'http_req_duration{phase:measure,op:read}': ['max>=0'],
    'http_reqs{phase:measure}': ['count>=0'],
    'dropped_iterations{phase:measure}': ['count>=0'],
    'bf_5xx{phase:measure}': ['count>=0'],
  },
};

export function run() {
  readOnlyIteration();
}
