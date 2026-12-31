// k6 load test for SkillBridge AI core read endpoints
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "10s", target: 10 },
    { duration: "20s", target: 25 },
    { duration: "10s", target: 0 },
  ],
  thresholds: {
    http_req_duration: ["p(95)<500"],
    http_req_failed: ["rate<0.01"],
  },
};

const BASE = __ENV.API_URL || "http://127.0.0.1:8000";

export default function () {
  const h = http.get(`${BASE}/api/v1/health`);
  check(h, { "health 200": (r) => r.status === 200 });

  const s = http.get(`${BASE}/api/v1/lessons/skills`);
  check(s, { "skills 200": (r) => r.status === 200 });

  const j = http.get(`${BASE}/api/v1/jobs?page_size=10`);
  check(j, { "jobs 200": (r) => r.status === 200 });

  sleep(0.5);
}
