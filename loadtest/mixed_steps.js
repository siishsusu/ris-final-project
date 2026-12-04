// E4: stepped arrival rate with a fixed number of instances (open model).
//   k6 run -e BASE_URL=http://localhost -e STEPS=800,900,1000 -e STEP_S=60 -e WARMUP_S=30 loadtest/mixed_steps.js
// COOLDOWN_S > 0 inserts a 100 rps pause after every step (not measured).
// A warm-up phase (half of the first step's rate, WARMUP_S seconds, 0 = off) runs first so that
// the first measured step does not include the cold start of pools and connections.
import { mixedIteration } from './lib.js';

const STEPS = (__ENV.STEPS || '600,800,1000,1200,1400').split(',').map(Number);
const STEP_S = Number(__ENV.STEP_S || 60);
const WARMUP_S = Number(__ENV.WARMUP_S || 0);
const COOLDOWN_S = Number(__ENV.COOLDOWN_S || 0);   // low-rate pause between steps so a backlog is drained

function phase(rate, startS, durS, tags) {
  return {
    executor: 'constant-arrival-rate',
    rate,
    timeUnit: '1s',
    duration: `${durS}s`,
    startTime: `${startS}s`,
    exec: 'run',
    tags,
    // all phases are initialised at start, so pre-allocate only a tenth of the rate;
    // more VUs are created on demand up to maxVUs
    preAllocatedVUs: Math.max(20, Math.ceil(rate / 10)),
    maxVUs: rate * 2 + 100,
  };
}

const scenarios = {};
const thresholds = {};
if (WARMUP_S > 0) {
  scenarios.warmup = phase(Math.max(50, Math.floor(STEPS[0] / 2)), 0, WARMUP_S, { step: 'warmup' });
}
STEPS.forEach((rate, i) => {
  const start = WARMUP_S + i * (STEP_S + COOLDOWN_S);
  scenarios[`step_${rate}`] = phase(rate, start, STEP_S, { step: String(rate) });
  if (COOLDOWN_S > 0 && i < STEPS.length - 1) {
    scenarios[`cooldown_${i}`] = phase(100, start + STEP_S, COOLDOWN_S, { step: 'cooldown' });
  }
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
