# Medeepovi HMS — Kubernetes Microservices Orchestration & Autoscaling

End-to-end **Hospital Management System** built with **Python** and **Django**, backed by **MySQL** (with **phpMyAdmin** support), packaged as independently deployable microservices, and operated across **local / dev / staging / production** with Docker, Kubernetes (Kustomize), Helm, Terraform, HPA autoscaling, and Prometheus/Grafana.

## Hospital Modules & Features

- **Admin Module** — Full permissions across every module (Operations, Receptionist, Doctor, Pharmacy, Lab, HR & Payroll, Patient Portal, Billing, Notifications).
- **Patient Portal** — Check doctor availabilities and shift timings, book **Online / Offline** appointments, and view personal appointments, bills/invoices (with reference IDs and medicine/lab test names), prescriptions, dispensed medicines, and lab report histories.
- **Doctor Module** — View belonging patients (booked by receptionists or patients), clinical demographics/allergies, update diagnosis/status, prescribe medicines, and order lab tests.
- **Receptionist Module** — Register new **IP / OP** patients (auto-generated ascending `IP-xxxx` / `OP-xxxx` & `MRN-xxxx` IDs), book doctor consultations and **multi-selected lab tests** after Cash/UPI/Card payment, collect pending invoices, and print itemized receipts for appointments, lab reports, and medicines.
- **Pharmacist Module** — Manage medicine inventory (auto-generated `MED-xxx` SKU, cost, discount, stock, expiry alerts) and dispense **multi-selected medicines** after Cash/UPI/Card payment with automatic stock deduction and itemized medicine invoices.
- **HR Module** — Create, update, and delete staff (**doctors, nurses, receptionists, lab assistants, pharmacists, workers**) with auto-generated ascending IDs (`DOC-xxx` / `EMP-xxx`), plus salaries, leaves, daily attendance/presents, and HR activities.
- **Lab Module** — Process ordered lab tests and publish results & normal ranges to patient histories.

## Stack & Infrastructure

| Layer | Technologies |
| --- | --- |
| Application | Django 6, Django REST Framework, Celery, Redis, MySQL 8 / MariaDB (`mysqlclient` / `PyMySQL`), WhiteNoise, Gunicorn |
| Auth & Security | Role-based Django session login (`/login/`), HS256/OIDC Bearer JWT (`/api/auth/token/`), `X-Internal-Service-Token`, `Sec-Fetch-Site` CSRF defense |
| Services | Portal UI, API gateway (HTTP proxy), patient, doctor, appointment, billing, notification, pharmacy, lab, HR + Celery worker |
| Containers | Multi-stage Dockerfile (`bpavitro1/medeepovi-hms`), Docker Compose (MySQL 8.4, phpMyAdmin, Redis 7, Nginx, all microservices, Celery worker) |
| Kubernetes | RollingUpdate zero-downtime Deployments, `preStop` hooks, Services, Ingress-NGINX, ConfigMaps, Secrets, NetworkPolicies, PDBs, DB migration Job |
| Autoscaling | HorizontalPodAutoscaler (`autoscaling/v2` CPU/memory) scaling 10+ replicas + `scripts/loadtest-k6.js` (99.9% availability target) |
| Platform | Terraform AWS modules (`ap-southeast-2`): VPC (IGW/NAT), Amazon EKS, RDS MySQL 8, CloudWatch logs, S3 + DynamoDB remote state |
| Observability | `/healthz`, `/readyz`, `/metrics`, 12-panel Grafana dashboard, 16 Alertmanager alert rules |
| Delivery | Kustomize overlays + Helm chart (`dev` / `staging` / `production`) |
| Observability | `/healthz`, `/readyz`, `/metrics` (Prometheus, token-protected), Grafana dashboard, Alertmanager rules |
| CI/CD | GitHub Actions: Django check + tests → Docker build → Kustomize validation → Helm deploy |

---

## How to Run the Application

### Option A: Local Python + XAMPP MySQL & phpMyAdmin (Windows)

1. **Start MySQL in XAMPP** and open **phpMyAdmin** (`http://localhost/phpmyadmin`).
2. **Create the database** in phpMyAdmin:
   ```sql
   CREATE DATABASE medeepovi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. **Create `.env`** from `.env.dev` (or configure `.env.staging` / `.env.production` for deployed environments):
   ```powershell
   Copy-Item .env.dev .env
   ```
   *(For local XAMPP MySQL without Docker, set `MYSQL_HOST=127.0.0.1`, `MYSQL_PORT=3306`, `MYSQL_USER=root`, `MYSQL_PASSWORD=`, `LOCAL_DATA_MODE=true`, and `DATABASE_URL=` in `.env`.)*
4. **Create a virtual environment and install dependencies**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
5. **Run migrations, seed demo data & role accounts, and start the portal**:
   ```powershell
   $env:DJANGO_SETTINGS_MODULE="hms.settings.local"
   $env:DJANGO_SECRET_KEY="local-dev-only-secret-key-minimum-32-bytes"
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver 127.0.0.1:8047
   ```
6. Open `http://127.0.0.1:8047/` in your browser, and inspect tables anytime in phpMyAdmin (`http://localhost/phpmyadmin` → `medeepovi`).

### Seeded Accounts (`python manage.py seed_demo`)

| Role | Username | Password | Landing Portal |
| --- | --- | --- | --- |
| **Administrator** | `admin` | `Admin@12345` | Full access to all modules (`/`) |
| **Patient** | `patient1` | `Patient@123` | Patient Portal (`/portal/patient/`) |
| **Patient 2** | `patient2` | `Patient@123` | Patient Portal (`/portal/patient/`) |
| **Doctor (Cardiology)** | `dr_priya` | `Doctor@123` | Doctor Desk (`/portal/doctor/`) |
| **Doctor (Emergency)** | `dr_marcus` | `Doctor@123` | Doctor Desk (`/portal/doctor/`) |
| **Receptionist** | `receptionist` | `Reception@123` | Receptionist Desk (`/portal/receptionist/`) |
| **Pharmacist** | `pharmacist` | `Pharma@123` | Pharmacy Desk (`/portal/pharmacist/`) |
| **HR Manager** | `hr_manager` | `HrAdmin@123` | HR & Payroll (`/portal/hr/`) |
| **Lab Assistant** | `lab_tech` | `LabTech@123` | Lab Reports (`/portal/lab/`) |

New patients can also self-register at `/register/`.

### Option B: Full Microservices Stack via Docker Compose (MySQL + phpMyAdmin + Redis + Nginx)

```bash
cp .env.dev .env
docker compose up --build -d
```

| Service | URL / Port | Notes |
| --- | --- | --- |
| Portal UI | `http://localhost:8047` | Hospital Operations Portal |
| API Gateway | `http://localhost:8000` | Aggregated REST endpoints (`/api/gateway/overview/`, `/api/gateway/health/`) |
| Nginx Edge | `http://localhost:8088` | Routes `/api/*` → gateway, `/` → portal |
| **phpMyAdmin** | `http://localhost:8081` | Pre-connected to the `mysql` container (`medeepovi` DB) |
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

| Env | Namespace | Replica posture | HPA |
| --- | --- | --- | --- |
| local | hms-local | 1× each | off |
| dev | hms-dev | 1× each | 1–3 @ 70% CPU |
| staging | hms-staging | 2× each | 2–6 @ 65% CPU |
| production | hms-production | 2–4× (`doctor`: 2, `appointment`: 4, others: 3) | 2–12 @ 60% CPU |

## Terraform (AWS `ap-southeast-2` + Remote State)

```bash
# 1. Bootstrap S3 state bucket + DynamoDB lock table once
cd terraform/backend-bootstrap
terraform init && terraform apply

# 2. Provision dev / staging / production (VPC, EKS, RDS MySQL)
cd ../environments/dev
cp terraform.tfvars.example terraform.tfvars   # set db_password
terraform init -backend-config=backend.hcl
terraform plan
```

## Peak Traffic Load Test (HPA Verification)

```bash
k6 run -e BASE_URL=https://hms.staging.example.com -e USERNAME=admin -e PASSWORD=Admin@12345 scripts/loadtest-k6.js
```

## API surface (gateway)

- `POST /api/auth/token/` — exchange username/password for a Bearer JWT
- `GET /api/gateway/overview/` — aggregated service counts
- `GET /api/gateway/health/` — aggregated downstream `/readyz` status
- `GET/POST /api/patients/` · `/api/doctors/` · `/api/appointments/` · `/api/invoices/` · `/api/notifications/` · `/api/medicines/` · `/api/prescriptions/` · `/api/dispenses/` · `/api/lab-orders/` · `/api/hr/staff/` · `/api/hr/salaries/` · `/api/hr/leaves/` · `/api/hr/attendance/` · `/api/hr/activities/`
- `GET /healthz` · `GET /readyz` · `GET /metrics`

## License

MIT
