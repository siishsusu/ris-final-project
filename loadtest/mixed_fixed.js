// E1: fixed arrival rate, 80% reads / 20% sales. Warm-up and measurement are separate phases.
//   k6 run -e BASE_URL=http://localhost -e RATE=100 -e SEED=1 loadtest/mixed_fixed.js
import { mixedIteration, vuBudget } from './lib.js';

const RATE = Number(__ENV.RATE || 100);
const WARMUP_S = Number(__ENV.WARMUP_S || 30);
const MEASURE_S = Number(__ENV.MEASURE_S || 60);

function phase(name, startS, durS) {
  return {
    executor: 'constant-arrival-rate',
    rate: RATE,
    timeUnit: '1s',
    duration: `${durS}s`,
    startTime: `${startS}s`,
    exec: 'run',
    tags: { phase: name },
    ...vuBudget(RATE),
  };
}

export const options = {
  scenarios: {
    warmup: phase('warmup', 0, WARMUP_S),
    measure: phase('measure', WARMUP_S, MEASURE_S),
  },
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  // "max>=0" thresholds always pass; they only make k6 report these tagged sub-metrics
  thresholds: {
    'http_req_duration{phase:measure,op:read}': ['max>=0'],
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

export function run() {
  mixedIteration();
}
