# MedScale HMS — Kubernetes Microservices Orchestration & Autoscaling

End-to-end **Hospital Management System** built with **Python** and **Django**, backed by **MySQL** (with **phpMyAdmin** support), packaged as independently deployable microservices, and operated across **local / dev / staging / production** with Docker, Kubernetes (Kustomize), Helm, Terraform, HPA autoscaling, and Prometheus/Grafana.

## Stack & capabilities

| Layer | Technologies |
| --- | --- |
| Application | Django 6, Django REST Framework, Celery, Redis, MySQL 8 (`mysqlclient` / `PyMySQL`), WhiteNoise, Gunicorn |
| Auth & Security | Django session login (`/login/`), HS256/OIDC Bearer JWT (`/api/auth/token/`), `X-Internal-Service-Token`, `Sec-Fetch-Site` CSRF defense |
| Services | Portal UI, API gateway, patient, doctor, appointment, billing, notification + Celery worker |
| Containers | Multi-stage Dockerfile, Docker Compose (MySQL 8.4, phpMyAdmin, Redis 7, Nginx, microservices, Celery worker) |
| Kubernetes | Deployments, Services, Ingress-NGINX, ConfigMaps, Secrets, NetworkPolicies, PDBs, DB migration Job |
| Autoscaling | HorizontalPodAutoscaler (`autoscaling/v2` CPU/memory) with environment-specific min/max replicas |
| Delivery | Kustomize overlays + Helm chart (`dev` / `staging` / `production`) |
| Observability | `/healthz`, `/readyz`, `/metrics` (Prometheus, token-protected), Grafana dashboard, Alertmanager rules |
| CI/CD | GitHub Actions: Django check + tests → Docker build → Kustomize validation → Helm deploy |

## Architecture

```
Client → Ingress-NGINX → portal | api-gateway
                              ↓
        patient · doctor · appointment · billing · notification
                              ↓
                 MySQL 8 (+ phpMyAdmin) · Redis · Celery worker
                              ↓
               Prometheus scrapes /metrics → HPA scales pods
```

Each service process selects its URLConf via `DJANGO_SERVICE`:

`portal` | `gateway` | `patient` | `doctor` | `appointment` | `billing` | `notification`

---

## How to run the application

### Option A: Local Python + XAMPP MySQL & phpMyAdmin (Windows)

1. **Start MySQL in XAMPP** and open **phpMyAdmin** (`http://localhost/phpmyadmin`).
2. **Create the database** in phpMyAdmin (SQL tab or Databases tab):
   ```sql
   CREATE DATABASE hms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. **Create `.env`** from `.env.example` and verify the MySQL settings (defaults match XAMPP `root` with empty password on `127.0.0.1:3306`):
   ```powershell
   Copy-Item .env.example .env
   ```
4. **Create a virtual environment and install dependencies**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
5. **Run migrations, seed demo data & users, and start the portal**:
   ```powershell
   $env:DJANGO_SETTINGS_MODULE="hms.settings.local"
   $env:DJANGO_SECRET_KEY="local-dev-secret"
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver 127.0.0.1:8047
   ```
6. **Open the application & phpMyAdmin**:
   - **Portal UI**: `http://127.0.0.1:8047/` (sign in with `admin` / `Admin@12345` or `clinician` / `Clinician@123`)
   - **phpMyAdmin**: `http://localhost/phpmyadmin` → select database `hms` to inspect all tables (`patients_patient`, `doctors_doctor`, `appointments_appointment`, `billing_invoice`, `notifications_notification`, `auth_user`, etc.)
   - **API JWT token**:
     ```powershell
     curl -X POST http://127.0.0.1:8047/api/auth/token/ -H "Content-Type: application/json" -d "{\"username\":\"admin\",\"password\":\"Admin@12345\"}"
     ```

### Option B: Full Microservices Stack via Docker Compose (MySQL + phpMyAdmin + Redis + Nginx)

```bash
cp .env.example .env   # optional: customize passwords/tokens
docker compose up --build -d
```

| Service | URL / Port | Notes |
| --- | --- | --- |
| Portal UI | `http://localhost:8047` | Operations dashboard (login: `admin` / `Admin@12345`) |
| API Gateway | `http://localhost:8000` | Aggregated REST endpoints (`/api/gateway/overview/`, `/api/gateway/health/`) |
| Nginx Edge | `http://localhost:8088` | Routes `/api/*` → gateway, `/` → portal |
| **phpMyAdmin** | `http://localhost:8081` | Pre-connected to the `mysql` container (`hms` DB) |
| MySQL 8.4 | `localhost:3307` | Host port `3307` avoids conflicting with XAMPP port `3306` |
| Redis 7 | `localhost:6380` | Celery broker & result backend |

---

## Kubernetes & Helm

```bash
# Kustomize
kubectl apply -k k8s/overlays/dev
kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/production

# Helm
helm upgrade --install hms ./helm/hospital-hms \
  -f ./helm/hospital-hms/values/dev.yaml \
  -n hms-dev --create-namespace
```

Environment profiles (aligned with the portal Orchestration page):

| Env | Namespace | Replica posture | HPA |
| --- | --- | --- | --- |
| local | hms-local | 1× each | off |
| dev | hms-dev | 1× each | 1–3 @ 70% CPU |
| staging | hms-staging | 2× each | 2–6 @ 65% CPU |
| production | hms-production | 2–4× (`doctor`: 2, `appointment`: 4, others: 3) | 2–12 @ 60% CPU |

## Terraform

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars   # set db_password
terraform init
terraform plan
```

Modules under `terraform/modules/` scaffold network, EKS cluster, and RDS MySQL database topology for each environment.

## API surface (gateway)

- `POST /api/auth/token/` — exchange username/password for a Bearer JWT
- `GET /api/gateway/overview/` — aggregated service counts
- `GET /api/gateway/health/` — aggregated downstream `/readyz` status
- `GET/POST /api/patients/` · `/api/doctors/` · `/api/appointments/` · `/api/invoices/` · `/api/notifications/`
- `GET /healthz` · `GET /readyz` · `GET /metrics`

## License

MIT
