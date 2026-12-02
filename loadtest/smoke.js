// Quick end-to-end check through nginx: health, read, sale, retry with the same key.
//   k6 run -e BASE_URL=http://localhost loadtest/smoke.js
import http from 'k6/http';
import { check, fail } from 'k6';
import { BASE_URL, uuid, postJson } from './lib.js';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const h = http.get(`${BASE_URL}/health`);
  check(h, { 'health 200': (r) => r.status === 200 }) || fail('API not ready');

  const a = http.get(`${BASE_URL}/books/1/availability`);
  check(a, { 'availability 200': (r) => r.status === 200 });

  const key = uuid();
  const body = { store_id: 4, book_id: 1, qty: 1 };
  const r1 = postJson('/sales', body, key, 'sale');
  check(r1, { 'sale 201': (r) => r.status === 201 });
  const r2 = postJson('/sales', body, key, 'sale');
  check(r2, {
    'retry 201': (r) => r.status === 201,
    'same sale_id': (r) => r.json('sale_id') === r1.json('sale_id'),
  });
  const r3 = postJson('/sales', { ...body, qty: 2 }, key, 'sale');
  check(r3, { 'changed body, same key -> 409': (r) => r.status === 409 });
}
