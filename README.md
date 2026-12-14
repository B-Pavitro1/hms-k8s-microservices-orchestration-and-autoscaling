# MedScale HMS — Kubernetes Microservices Orchestration & Autoscaling

End-to-end **Hospital Management System** built with **Python** and **Django**, packaged as independently deployable microservices and operated across **local / dev / staging / production** with Docker, Kubernetes (Kustomize), Helm, Terraform, HPA autoscaling, and Prometheus/Grafana.

## What it demonstrates

| Layer | Skills & tools |
| --- | --- |
| Application | Django 5+/6, Django REST Framework, Celery, Redis, PostgreSQL/SQLite, WhiteNoise, Gunicorn |
| Services | Portal UI, API gateway, patient, doctor, appointment, billing, notification microservices |
| Containers | Multi-stage Dockerfile, Docker Compose (Postgres, Redis, Nginx, workers) |
| Kubernetes | Deployments, Services, Ingress-NGINX, ConfigMaps, Secrets, NetworkPolicies, PDBs |
| Autoscaling | HorizontalPodAutoscaler (CPU/memory) with env-specific min/max |
| Delivery | Kustomize overlays + Helm chart values for `dev` / `staging` / `production` |
| Platform | Terraform modules for VPC, EKS-style cluster, and managed Postgres |
| Observability | `/healthz`, `/readyz`, `/metrics` (Prometheus), Grafana dashboard, Alertmanager rules |
| CI/CD | GitHub Actions: test → image build → Kustomize validate → Helm deploy |

## Architecture

```
Client → Ingress-NGINX → portal | api-gateway
                              ↓
        patient · doctor · appointment · billing · notification
                              ↓
                     PostgreSQL · Redis · Celery worker
                              ↓
              Prometheus scrapes /metrics → HPA scales pods
```

Each process selects its URLConf with `DJANGO_SERVICE`:

`portal` | `gateway` | `patient` | `doctor` | `appointment` | `billing` | `notification`

## Quick start (local portal)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_SETTINGS_MODULE=hms.settings.local
export DJANGO_SECRET_KEY=local-dev-secret
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8047
```

Open the operations portal, then explore:

- **Operations** — care-floor stats + cluster pulse  
- **Orchestration** — desired replicas / HPA bands per environment  
- **Patients / Doctors / Appointments / Billing / Notifications**  
- REST APIs under `/api/` and gateway overview at `/api/gateway/overview/`

## Docker Compose (full stack)

```bash
docker compose up --build -d
```

| Service | Port |
| --- | --- |
| Portal | `8047` |
| API gateway | `8000` |
| Nginx edge | `8088` |
| Postgres | `5433` |
| Redis | `6380` |

## Kubernetes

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
| production | hms-production | 2–4× (appointment peaks at 4) | 3–12 @ 60% CPU |

## Terraform

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars   # set db_password
terraform init
terraform plan
```

Modules under `terraform/modules/` cover network, cluster, and database scaffolding for each environment.

## Project layout

```
apps/                 Django domain apps + portal dashboard
hms/                  Project settings (local/dev/staging/production) + service URLConfs
templates/ static/    Operations UI
k8s/                  Base manifests + env overlays (Kustomize)
helm/hospital-hms/    Helm chart + values/{dev,staging,production}.yaml
terraform/            IaC modules + environment roots
monitoring/           Prometheus, alerts, Grafana dashboard
configs/              Env value files
nginx/                Compose edge proxy
scripts/              Container entrypoint
.github/workflows/    CI + deploy
```

## API surface (gateway)

- `GET /api/gateway/overview/` — aggregated service counts  
- `GET/POST /api/patients/` · `/api/doctors/` · `/api/appointments/` · `/api/invoices/` · `/api/notifications/`  
- `GET /healthz` · `GET /readyz` · `GET /metrics`

## Resume / portfolio notes

This repository is structured as a second DevOps portfolio project: a real hospital domain application plus the orchestration, autoscaling, multi-environment delivery, and observability stack expected in production platform work.

## License

MIT
