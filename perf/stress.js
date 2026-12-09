// Стресовий профіль: ті самі запити, але навантаження в 2–8 разів понад розрахункові 500 VU.
import { check, sleep } from 'k6';
import http from 'k6/http';
import { body } from './load.js';

export const options = {
  stages: [
    { duration: '15s', target: 1000 },
    { duration: '20s', target: 1000 },
    { duration: '15s', target: 2000 },
    { duration: '20s', target: 2000 },
    { duration: '15s', target: 4000 },
    { duration: '20s', target: 4000 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<800'],
    http_req_failed: ['rate<0.01'],
  },
};

const BASE = __ENV.BASE_URL || 'http://localhost:8000';

export default function () {
  const res = http.post(`${BASE}/letters/delivery-date`, body(), {
    headers: { 'Content-Type': 'application/json' },
    timeout: '10s',
  });
  check(res, {
    'статус 200': (r) => r.status === 200,
    'є дата доставки': (r) => r.status === 200 && /^\d{4}-\d{2}-\d{2}$/.test(r.json('deliver_on')),
  });
  sleep(0.5);
}
