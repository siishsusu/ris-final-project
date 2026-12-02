// Shared k6 helpers for E1/E4 (and E2 read-only runs).
// Contract: docs/http-api.md  (store_id, book_id, qty; header Idempotency-Key = UUID)
import http from 'k6/http';
import exec from 'k6/execution';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

export const BASE_URL = __ENV.BASE_URL || 'http://localhost';
const BOOK_COUNT = Number(__ENV.BOOK_COUNT || 20000);
// Stores are locations 4..10 (1..3 are warehouses: selling from them returns 422)
const STORE_IDS = (__ENV.STORE_IDS || '4,5,6,7,8,9,10').split(',').map(Number);
const SALE_PERCENT = Number(__ENV.SALE_PERCENT || 20);   // 20 => 80% reads / 20% sales
const SEED = Number(__ENV.SEED || 1);

// 409 is an expected business answer, so it must not count as http_req_failed
http.setResponseCallback(http.expectedStatuses(200, 201, 409));

export const bfOk = new Counter('bf_ok');                 // 200/201
export const bfExpected409 = new Counter('bf_expected_409');
export const bfUnexpected4xx = new Counter('bf_unexpected_4xx');
export const bf5xx = new Counter('bf_5xx');
export const bfTransportErr = new Counter('bf_transport_err');

function classify(res) {
  if (res.status === 0) bfTransportErr.add(1);
  else if (res.status >= 500) bf5xx.add(1);
  else if (res.status === 409) bfExpected409.add(1);
  else if (res.status >= 400) bfUnexpected4xx.add(1);
  else bfOk.add(1);
}

// 32-bit integer mix: same iteration number + same SEED => same request in every configuration
function mix(x) {
  x = Math.imul(x ^ (x >>> 16), 0x45d9f3b);
  x = Math.imul(x ^ (x >>> 16), 0x45d9f3b);
  return (x ^ (x >>> 16)) >>> 0;
}

function strHash(s) {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (Math.imul(h, 31) + s.charCodeAt(i)) | 0;
  return h >>> 0;
}

// Random UUID v4 (keys must be unique per run: they live in the DB forever)
export function uuid() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
  });
}

export function postJson(path, body, key, op) {
  return http.post(`${BASE_URL}${path}`, JSON.stringify(body), {
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
    tags: { op },
  });
}

export function readAvailability(bookId) {
  const res = http.get(`${BASE_URL}/books/${bookId}/availability`, { tags: { op: 'read' } });
  classify(res);
  check(res, { 'read 200': (r) => r.status === 200 });
  return res;
}

export function sell(storeId, bookId, qty = 1) {
  const res = postJson('/sales', { store_id: storeId, book_id: bookId, qty }, uuid(), 'sale');
  classify(res);
  check(res, { 'sale 201 or 409': (r) => r.status === 201 || r.status === 409 });
  return res;
}

// Sales walk through the (store, book) pairs with a fixed stride that is coprime with the
// number of pairs. Inside one run no pair is sold twice, so the 5-40 unit stock of a pair
// is not exhausted by chance and the comparison stays free of 409. The start offset depends
// on SEED and on the scenario name, so repeats use different pairs.
const PAIRS = STORE_IDS.length * BOOK_COUNT;
const STRIDE = 99991;   // prime; coprime with 7 * 20000 and with any BOOK_COUNT that is not a multiple of it

function salePair(n, base) {
  const start = mix(base ^ 0x5bd1e995) % PAIRS;
  const pair = (start + n * STRIDE) % PAIRS;
  return { storeId: STORE_IDS[pair % STORE_IDS.length], bookId: Math.floor(pair / STORE_IDS.length) + 1 };
}

// One iteration of the base mix. The operation (read or sale) comes from the iteration
// number, so the sequence is identical for every instance count.
export function mixedIteration() {
  const n = exec.scenario.iterationInTest;
  const base = (strHash(exec.scenario.name) + SEED * 7919) | 0;
  const pick = mix((base + n * 3) | 0);
  if (pick % 100 < SALE_PERCENT) {
    const { storeId, bookId } = salePair(n, base);
    sell(storeId, bookId, 1);
  } else {
    readAvailability((mix((base + n * 3 + 1) | 0) % BOOK_COUNT) + 1);
  }
}

// Read-only flow for E2 (cache on/off): a fixed pool of IDs so that repeats occur
export function readOnlyIteration() {
  const pool = Number(__ENV.ID_POOL || 200);
  const n = exec.scenario.iterationInTest;
  readAvailability((mix(n + SEED * 7919) % pool) + 1);
}

export function vuBudget(rate) {
  return { preAllocatedVUs: Math.max(50, Math.ceil(rate / 2)), maxVUs: rate * 2 + 100 };
}
