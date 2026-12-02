// E4: stepped arrival rate with a fixed number of instances (open model).
//   k6 run -e BASE_URL=http://localhost -e STEPS=50,100,200,300,400 -e STEP_S=60 loadtest/mixed_steps.js
import { mixedIteration } from './lib.js';

const STEPS = (__ENV.STEPS || '50,100,200,300,400').split(',').map(Number);
const STEP_S = Number(__ENV.STEP_S || 60);

const scenarios = {};
const thresholds = {};
STEPS.forEach((rate, i) => {
  scenarios[`step_${rate}`] = {
    executor: 'constant-arrival-rate',
    rate,
    timeUnit: '1s',
    duration: `${STEP_S}s`,
    startTime: `${i * STEP_S}s`,
    exec: 'run',
    tags: { step: String(rate) },
    // do not pre-allocate VUs for every step at start (they all exist from the beginning)
    preAllocatedVUs: Math.max(20, Math.ceil(rate / 10)),
    maxVUs: rate * 2 + 100,
  };
  for (const m of ['http_req_duration{op:read}', 'http_req_duration{op:sale}']) {
    thresholds[m.replace('}', `,step:${rate}}`)] = ['max>=0'];
  }
  for (const m of ['http_reqs', 'dropped_iterations', 'bf_ok', 'bf_expected_409',
                   'bf_unexpected_4xx', 'bf_5xx', 'bf_transport_err']) {
    thresholds[`${m}{step:${rate}}`] = ['count>=0'];
  }
});

export const options = {
  scenarios,
  thresholds,
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

export function run() {
  mixedIteration();
}
