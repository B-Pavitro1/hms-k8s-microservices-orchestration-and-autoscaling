# Architecture

## Service boundaries

| Service | Responsibility | Django role (`DJANGO_SERVICE`) |
| --- | --- | --- |
| portal | Operations UI | `portal` |
| api-gateway | Edge reverse proxy (`LOCAL_DATA_MODE=false`) + aggregation | `gateway` |
| patient-service | MRN / IP-OP registry & demographics | `patient` |
| doctor-service | Clinical staff roster & shift timings | `doctor` |
| appointment-service | Scheduling, online/offline visits, consultations | `appointment` |
| billing-service | Invoices & Cash/UPI/Card payment records | `billing` |
| notification-service | Async messaging (+ Celery worker) | `notification` |
| pharmacy-service | Medicine stock, prescriptions & dispensing | `pharmacy` |
| lab-service | Lab test orders & diagnostic reports | `lab` |
| hr-service | Staff CRUD, salaries, leaves, attendance & activities | `hr` |

## Authentication & trust boundaries

1. **Portal UI**: Role-based Django session authentication (`/login/`, `/logout/`) with CSRF & `Sec-Fetch-Site` enforcement.
2. **REST APIs**: Bearer JWT (`Authorization: Bearer <token>`, HS256 via `/api/auth/token/` or OIDC RS256 JWKS via `OIDC_JWKS_URL`) and session auth for browsers.
3. **Service-to-service**: `api-gateway` forwards caller `Authorization` headers and attaches `X-Internal-Service-Token` for internal downstream calls.
4. **Metrics**: `/metrics` requires either `METRICS_SCRAPE_TOKEN` (`X-Metrics-Token` or `Authorization: Bearer`) or an authenticated operator/service.

## Database & persistence

- **Primary RDBMS**: MySQL 8 / MariaDB (`apps.common.db.mysql_compat`, `utf8mb4`), managed via phpMyAdmin locally/Compose or Amazon RDS MySQL 8 in `ap-southeast-2`.
- **Schema migrations**: Run once via `db-migrate` container (Compose) or Kubernetes Job / Helm pre-upgrade hook (`RUN_MIGRATIONS=false` on application pods to avoid multi-replica migration races).
- **Environment files**: `.env.dev`, `.env.staging`, `.env.production` (secrets injected from AWS Secrets Manager / Kubernetes Secrets in deployed environments).

## Zero-downtime orchestration & autoscaling

- Deployments configure `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`), `terminationGracePeriodSeconds: 30`, `preStop: sleep 5`, `/readyz` + `/healthz` probes, and `PodDisruptionBudgets`.
- `HorizontalPodAutoscaler` (`autoscaling/v2`) scales workloads across CPU & memory targets (`dev`: 1–3, `staging`: 2–6, `production`: up to 12 replicas), monitored by 12 Grafana panels and 16 Alertmanager rules, and verified via `scripts/loadtest-k6.js`.
