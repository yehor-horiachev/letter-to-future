// Відкрита модель навантаження (додаткове завдання варіанта 4).
// Запити надходять із постійною частотою незалежно від того, як швидко відповідає сервіс,
// як листи новорічної розсилки: користувачі не чекають, поки сервіс обробить попередніх.
import http from 'k6/http';
import { check } from 'k6';
import { body } from './load.js';

export const options = {
  scenarios: {
    new_year_mailing: {
      executor: 'constant-arrival-rate',
      rate: 900,               // 900 запитів/с ≈ стільки ж, скільки дають 500 VU із паузою 0,5 с у load.js
      timeUnit: '1s',
      duration: '40s',
      preAllocatedVUs: 100,    // VU тут лише «виконавці»; k6 додає нових, якщо відповіді затримуються
      maxVUs: 1500,
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<800'],
    http_req_failed: ['rate<0.01'],
    dropped_iterations: ['count<1'],   // запити, які k6 не встиг надіслати: VU скінчилися
  },
};

const BASE = __ENV.BASE_URL || 'http://localhost:8000';

export default function () {
  // без sleep: темп задає executor, а не тривалість ітерації
  const res = http.post(`${BASE}/letters/delivery-date`, body(), {
    headers: { 'Content-Type': 'application/json' },
  });
  check(res, {
    'статус 200': (r) => r.status === 200,
    'є дата доставки': (r) => /^\d{4}-\d{2}-\d{2}$/.test(r.json('deliver_on')),
  });
}
