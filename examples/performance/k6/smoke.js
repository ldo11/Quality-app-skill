import http from 'k6/http';
import { check, sleep } from 'k6';

// Hard safety caps for PR/CI smoke tests (authorized local/staging targets only).
const MAX_VUS = 10;
const MAX_DURATION_S = 30;
const BASE_URL = __ENV.APP_BASE_URL || 'http://127.0.0.1:8089';
const ALLOW_REMOTE = __ENV.ALLOW_AUTHORIZED_TARGET === 'true';

if (!ALLOW_REMOTE && !/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?(\/|$)/.test(BASE_URL)) {
  throw new Error(
    `Refusing to load-test non-local URL (${BASE_URL}) without ALLOW_AUTHORIZED_TARGET=true.`
  );
}

const requestedVus = Math.max(1, Math.min(Number(__ENV.VUS || 5), MAX_VUS));
const durationSec = Math.max(1, Math.min(Number(__ENV.DURATION_S || 10), MAX_DURATION_S));

export const options = {
  vus: requestedVus,
  duration: `${durationSec}s`,
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '3s' }],
    http_req_duration: ['p(95)<500', 'p(99)<1000'],
  },
};

export default function () {
  const health = http.get(`${BASE_URL}/api/health`);
  check(health, { 'health 200': (r) => r.status === 200 });

  const tasks = http.get(`${BASE_URL}/api/tasks?limit=20`);
  check(tasks, { 'tasks 200': (r) => r.status === 200 });

  sleep(0.2);
}
