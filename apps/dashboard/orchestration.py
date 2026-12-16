"""Environment-aware Kubernetes orchestration & autoscaling inventory.

Used by the portal dashboard to show how HMS microservices are intended to
run across dev / staging / production. Values mirror the Helm/Kustomize
manifests in this repository so the UI and IaC stay aligned.
"""
from __future__ import annotations

from copy import deepcopy

from django.conf import settings

from apps.common.metrics import POD_REPLICAS_DESIRED

SERVICES = [
    {
        "name": "api-gateway",
        "role": "gateway",
        "port": 8000,
        "description": "Edge API gateway aggregating patient, doctor, appointment, billing, and notification APIs.",
    },
    {
        "name": "patient-service",
        "role": "patient",
        "port": 8001,
        "description": "Patient demographics, MRN registry, allergies, and care status.",
    },
    {
        "name": "doctor-service",
        "role": "doctor",
        "port": 8002,
        "description": "Physician roster, specialties, departments, and availability.",
    },
    {
        "name": "appointment-service",
        "role": "appointment",
        "port": 8003,
        "description": "Scheduling, check-in, priority queues, and visit lifecycle.",
    },
    {
        "name": "billing-service",
        "role": "billing",
        "port": 8004,
        "description": "Invoices, payments, and revenue cycle events.",
    },
    {
        "name": "notification-service",
        "role": "notification",
        "port": 8005,
        "description": "Email/SMS/in-app notifications via Celery workers.",
    },
    {
        "name": "pharmacy-service",
        "role": "pharmacy",
        "port": 8006,
        "description": "Medicine stock, expiry/discount rules, prescriptions, and dispensing.",
    },
    {
        "name": "lab-service",
        "role": "lab",
        "port": 8007,
        "description": "Diagnostic lab test orders and report history.",
    },
    {
        "name": "hr-service",
        "role": "hr",
        "port": 8008,
        "description": "Staff directory, salaries, leaves, attendance, and HR activities.",
    },
    {
        "name": "portal",
        "role": "portal",
        "port": 8047,
        "description": "Hospital operations portal and orchestration dashboard.",
    },
]

ENV_PROFILES = {
    "local": {
        "label": "Local",
        "cluster": "docker-compose / kind",
        "namespace": "hms-local",
        "ingress_class": "nginx",
        "replicas": {
            "api-gateway": 1,
            "patient-service": 1,
            "doctor-service": 1,
            "appointment-service": 1,
            "billing-service": 1,
            "notification-service": 1,
            "portal": 1,
        },
        "hpa": {
            "enabled": False,
            "cpu_target": 70,
            "memory_target": 80,
            "min_replicas": 1,
            "max_replicas": 2,
        },
        "resources": {"cpu_request": "50m", "cpu_limit": "250m", "mem_request": "128Mi", "mem_limit": "256Mi"},
        "notes": "MySQL (phpMyAdmin) or SQLite fallback + eager Celery for fast local iteration.",
    },
    "dev": {
        "label": "Development",
        "cluster": "EKS / GKE (dev)",
        "namespace": "hms-dev",
        "ingress_class": "nginx",
        "replicas": {
            "api-gateway": 1,
            "patient-service": 1,
            "doctor-service": 1,
            "appointment-service": 1,
            "billing-service": 1,
            "notification-service": 1,
            "portal": 1,
        },
        "hpa": {
            "enabled": True,
            "cpu_target": 70,
            "memory_target": 80,
            "min_replicas": 1,
            "max_replicas": 3,
        },
        "resources": {"cpu_request": "100m", "cpu_limit": "500m", "mem_request": "256Mi", "mem_limit": "512Mi"},
        "notes": "Kustomize overlay `k8s/overlays/dev` with relaxed limits and feature flags.",
    },
    "staging": {
        "label": "Staging",
        "cluster": "EKS / GKE (staging)",
        "namespace": "hms-staging",
        "ingress_class": "nginx",
        "replicas": {
            "api-gateway": 2,
            "patient-service": 2,
            "doctor-service": 2,
            "appointment-service": 2,
            "billing-service": 2,
            "notification-service": 2,
            "portal": 2,
        },
        "hpa": {
            "enabled": True,
            "cpu_target": 65,
            "memory_target": 75,
            "min_replicas": 2,
            "max_replicas": 6,
        },
        "resources": {"cpu_request": "200m", "cpu_limit": "750m", "mem_request": "256Mi", "mem_limit": "768Mi"},
        "notes": "Production-like traffic replay; PDB + NetworkPolicies enabled.",
    },
    "production": {
        "label": "Production",
        "cluster": "EKS / GKE (production)",
        "namespace": "hms-production",
        "ingress_class": "nginx",
        "replicas": {
            "api-gateway": 3,
            "patient-service": 3,
            "doctor-service": 2,
            "appointment-service": 4,
            "billing-service": 3,
            "notification-service": 3,
            "portal": 3,
        },
        "hpa": {
            "enabled": True,
            "cpu_target": 60,
            "memory_target": 70,
            "min_replicas": 3,
            "max_replicas": 12,
        },
        "resources": {"cpu_request": "250m", "cpu_limit": "1000m", "mem_request": "512Mi", "mem_limit": "1Gi"},
        "notes": "HPA + custom metrics; multi-AZ; Prometheus rules and Grafana dashboards.",
    },
}


def get_environment_profile(env: str | None = None) -> dict:
    key = (env or settings.APP_ENV or "local").lower()
    if key not in ENV_PROFILES:
        key = "local"
    profile = deepcopy(ENV_PROFILES[key])
    profile["key"] = key
    services = []
    for svc in SERVICES:
        desired = profile["replicas"].get(svc["name"], 1)
        POD_REPLICAS_DESIRED.labels(service=svc["name"], environment=key).set(desired)
        services.append(
            {
                **svc,
                "desired_replicas": desired,
                "hpa_enabled": profile["hpa"]["enabled"],
                "hpa_min": profile["hpa"]["min_replicas"],
                "hpa_max": profile["hpa"]["max_replicas"],
                "cpu_target": profile["hpa"]["cpu_target"],
                "resources": profile["resources"],
                "status": "Healthy",
            }
        )
    profile["services"] = services
    profile["total_desired_pods"] = sum(s["desired_replicas"] for s in services)
    profile["autoscaling_enabled"] = profile["hpa"]["enabled"]
    profile["all_environments"] = [
        {"key": k, "label": v["label"], "pods": sum(v["replicas"].values())}
        for k, v in ENV_PROFILES.items()
    ]
    return profile
