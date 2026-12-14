# Microservices runtime

All HMS microservices share this Django codebase. Deployments differ only by:

- `DJANGO_SERVICE` → selects the service URLConf (`portal`, `gateway`, `patient`, …)
- `DJANGO_SETTINGS_MODULE` / `APP_ENV` → local, dev, staging, or production
- Kubernetes/Helm replica counts and HPA ranges

See `Dockerfile`, `docker-compose.yml`, `k8s/`, and `helm/hospital-hms/`.
