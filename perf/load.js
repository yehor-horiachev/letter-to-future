// Піковий профіль варіанта 4: новорічна розсилка — 0 → 500 VU за 10 с, утримання 30 с.
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 500 },  // сплеск: 500 віртуальних користувачів за 10 секунд
    { duration: '30s', target: 500 },  // утримання піку
    { duration: '5s', target: 0 },     // спад
  ],
  thresholds: {
    http_req_duration: ['p(95)<800'],  // вимога: 95 % запитів швидше за 800 мс
    http_req_failed: ['rate<0.01'],    // менше 1 % помилок
  },
};

const BASE = __ENV.BASE_URL || 'http://localhost:8000';

export function body() {
  // різні дані в кожному запиті: дата написання за 2026 рік або 29 лютого, термін 1..25
  const leap = Math.random() < 0.1;
  const day = Math.floor(Math.random() * 365);
  const writtenOn = leap ? '2028-02-29'
    : new Date(Date.UTC(2026, 0, 1 + day)).toISOString().slice(0, 10);
  const years = 1 + Math.floor(Math.random() * 25);
  return JSON.stringify({ written_on: writtenOn, years: years });
}

export default function () {
  const res = http.post(`${BASE}/letters/delivery-date`, body(), {
    headers: { 'Content-Type': 'application/json' },
  });
  check(res, {
    'статус 200': (r) => r.status === 200,
    'є дата доставки': (r) => /^\d{4}-\d{2}-\d{2}$/.test(r.json('deliver_on')),
  });
  sleep(0.5);
}
