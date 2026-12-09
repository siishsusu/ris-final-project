// E5: PROFILE=steady (розігрів + DUR_S при RATE) або PROFILE=spike (base -> spike -> recover).
import { sell, readOnlyIteration, vuBudget } from './lib.js';

const PROFILE = (__ENV.PROFILE || 'steady').toLowerCase();
const RATE = Number(__ENV.RATE || 800);
const WARMUP_S = Number(__ENV.WARMUP_S || 30);
const DUR_S = Number(__ENV.DUR_S || 240);
const BASE_RATE = Number(__ENV.BASE_RATE || 300);
const SPIKE_RATE = Number(__ENV.SPIKE_RATE || 1400);
const BASE_S = Number(__ENV.BASE_S || 120);
const SPIKE_S = Number(__ENV.SPIKE_S || 60);
const REC_S = Number(__ENV.REC_S || 240);
const SALE_SHARE = Number(__ENV.SALE_SHARE || 0.2);
const SALE_POOL = Number(__ENV.SALE_POOL || 2000);
const STORE_IDS = (__ENV.STORE_IDS || '4,5,6,7,8,9,10').split(',').map(Number);

const arrival = (name, rate, startS, durS) => ({
  executor: 'constant-arrival-rate', rate, timeUnit: '1s',
  duration: `${durS}s`, startTime: `${startS}s`, exec: 'run',
  tags: { phase: name }, ...vuBudget(rate),
});

let scenarios, phases;
if (PROFILE === 'steady') {
  scenarios = { warmup: arrival('warmup', RATE, 0, WARMUP_S), measure: arrival('measure', RATE, WARMUP_S, DUR_S) };
  phases = ['measure'];
} else if (PROFILE === 'spike') {
  scenarios = {
    warmup: arrival('warmup', BASE_RATE, 0, WARMUP_S),
    base: arrival('base', BASE_RATE, WARMUP_S, BASE_S),
    spike: arrival('spike', SPIKE_RATE, WARMUP_S + BASE_S, SPIKE_S),
    recover: arrival('recover', BASE_RATE, WARMUP_S + BASE_S + SPIKE_S, REC_S),
  };
  phases = ['base', 'spike', 'recover'];
} else throw new Error('PROFILE=steady|spike');

const thresholds = {};
for (const p of phases) {
  for (const op of ['read', 'sale']) thresholds[`http_req_duration{phase:${p},op:${op}}`] = ['max>=0'];
  for (const m of ['http_reqs', 'dropped_iterations', 'bf_ok', 'bf_5xx', 'bf_transport_err', 'bf_unexpected_4xx', 'bf_expected_409'])
    thresholds[`${m}{phase:${p}}`] = ['count>=0'];
}
export const options = { scenarios, thresholds, summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'] };

export function run() {
  if (Math.random() < SALE_SHARE) {
    sell(STORE_IDS[Math.floor(Math.random() * STORE_IDS.length)], Math.floor(Math.random() * SALE_POOL) + 1, 1);
  } else {
    readOnlyIteration();
  }
}
