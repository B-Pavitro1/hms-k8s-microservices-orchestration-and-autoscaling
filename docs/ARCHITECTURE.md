# Architecture

## Service boundaries

| Service | Responsibility | Django role (`DJANGO_SERVICE`) |
| --- | --- | --- |
| portal | Operations UI + orchestration dashboard | `portal` |
| api-gateway | Edge aggregation + shared REST surface | `gateway` |
| patient-service | MRN registry & demographics | `patient` |
| doctor-service | Clinical staff roster | `doctor` |
| appointment-service | Scheduling & visit lifecycle | `appointment` |
| billing-service | Invoices & payments | `billing` |
| notification-service | Async messaging (+ Celery worker) | `notification` |

## Authentication & trust boundaries

1. **Portal UI**: Django session authentication (`/login/`, `/logout/`) with CSRF & `Sec-Fetch-Site` enforcement.
2. **REST APIs**: Bearer JWT (`Authorization: Bearer <token>`, HS256 via `/api/auth/token/` or OIDC RS256 JWKS via `OIDC_JWKS_URL`) and session auth for browsers.
3. **Service-to-service**: `api-gateway` forwards caller `Authorization` headers and attaches `X-Internal-Service-Token` for internal downstream calls.
4. **Metrics**: `/metrics` requires either `METRICS_SCRAPE_TOKEN` (`X-Metrics-Token` or `Authorization: Bearer`) or an authenticated operator/service.

## Database & persistence

- **Primary RDBMS**: MySQL 8 (`django.db.backends.mysql`, `utf8mb4`), managed via phpMyAdmin in local/Compose setups or Amazon RDS MySQL in cloud environments.
- **Schema migrations**: Run once via `db-migrate` container (Compose) or Kubernetes Job / Helm pre-upgrade hook (`RUN_MIGRATIONS=false` on application pods to avoid multi-replica migration races).
- **Unit test fallback**: When neither `DATABASE_URL` nor `MYSQL_DATABASE` is configured (e.g., CI unit tests), settings fall back to SQLite.

## Configuration hierarchy

1. `hms/settings/base.py` — shared defaults
2. `local` / `dev` / `staging` / `production` — environment modules
3. Kubernetes ConfigMap + Secret (or Helm values)
4. Overlay / values files tune `DJANGO_ALLOWED_HOSTS`, replicas, and HPA

## Autoscaling

HPA targets CPU and memory utilization. `appointment-service` runs higher baseline replicas (`4`) in production because scheduling traffic is bursty, while `doctor-service` runs `2` baseline replicas. Custom gauges (`hms_active_appointments`, `hms_pod_replicas_desired`) are exported for Grafana and future custom-metric HPAs.
