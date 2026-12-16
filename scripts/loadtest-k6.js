// k6 peak-traffic load test for Medeepovi HMS HPA autoscaling & 99.9% availability verification.
// Run: k6 run -e BASE_URL=https://hms.staging.example.com -e USERNAME=admin -e PASSWORD=Admin@12345 scripts/loadtest-k6.js

import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "1m", target: 25 },
    { duration: "3m", target: 120 },
    { duration: "3m", target: 200 },
    { duration: "1m", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.001"], // 99.9% availability target
    http_req_duration: ["p(95)<800"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const USERNAME = __ENV.USERNAME || "admin";
const PASSWORD = __ENV.PASSWORD || "Admin@12345";

export function setup() {
  const res = http.post(
    `${BASE_URL}/api/auth/token/`,
    JSON.stringify({ username: USERNAME, password: PASSWORD }),
    { headers: { "Content-Type": "application/json" } }
  );
  check(res, { "auth token issued": (r) => r.status === 200 });
  return { token: res.json("access_token") };
}

export default function (data) {
  const headers = { Authorization: `Bearer ${data.token}` };

  const health = http.get(`${BASE_URL}/healthz`);
  check(health, { "healthz 200": (r) => r.status === 200 });

  const endpoints = [
    "/api/gateway/overview/",
    "/api/patients/",
    "/api/doctors/",
    "/api/appointments/",
    "/api/medicines/",
    "/api/lab-orders/",
  ];
  const path = endpoints[Math.floor(Math.random() * endpoints.length)];
  const apiRes = http.get(`${BASE_URL}${path}`, { headers });
  check(apiRes, { "api status 200": (r) => r.status === 200 });

  sleep(0.2);
}
