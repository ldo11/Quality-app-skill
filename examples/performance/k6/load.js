import http from 'k6/http';
import { check, sleep } from 'k6';

// Staged load test template — nightly or manual against authorized staging ONLY.
const MAX_VUS = 50;
const MAX_DURATION_S = 300;
const BASE_URL = __ENV.APP_BASE_URL || 'http://127.0.0.1:8089';
const ALLOW_REMOTE = __ENV.ALLOW_AUTHORIZED_TARGET === 'true';

if (!ALLOW_REMOTE && !/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?(\/|$)/.test(BASE_URL)) {
  throw new Error(
    `Refusing to load-test non-local URL (${BASE_URL}) without ALLOW_AUTHORIZED_TARGET=true.`
  );
}

const peakVus = Math.max(1, Math.min(Number(__ENV.PEAK_VUS || 20), MAX_VUS));
const plateauSec = Math.max(10, Math.min(Number(__ENV.PLATEAU_S || 60), MAX_DURATION_S - 50));

export const options = {
  stages: [
    { duration: '30s', target: peakVus },
    { duration: `${plateauSec}s`, target: peakVus },
    { duration: '20s', target: 0 },
  ],
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '15s' }],
    http_req_duration: ['p(95)<300', 'p(99)<600'],
  },
};

export default function () {
  const res = http.get(`${BASE_URL}/api/tasks?limit=20`);
  check(res, {
    'status is 200': (r) => r.status === 200,
    'has items': (r) => String(r.body).includes('items'),
  });
  sleep(1);
}
