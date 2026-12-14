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

## Configuration hierarchy

1. `hms/settings/base.py` — shared defaults  
2. `local` / `dev` / `staging` / `production` — environment modules  
3. Kubernetes ConfigMap + Secret (or Helm values)  
4. Overlay / values files tune replicas and HPA

## Autoscaling

HPA targets CPU and memory utilization. Appointment-service runs hotter replica counts in production because scheduling traffic is bursty. Custom gauges (`hms_active_appointments`, `hms_pod_replicas_desired`) are exported for Grafana and future custom-metric HPAs.
