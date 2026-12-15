.PHONY: install migrate seed run test compose-up compose-down k8s-dev k8s-staging k8s-prod helm-dev

export DJANGO_SETTINGS_MODULE ?= hms.settings.local
export DJANGO_SECRET_KEY ?= local-dev-secret
export PATH := $(HOME)/.local/bin:$(PATH)

install:
	python3 -m pip install -r requirements.txt

migrate:
	python3 manage.py migrate

seed:
	python3 manage.py seed_demo

run:
	python3 manage.py runserver 127.0.0.1:8047

test:
	python3 manage.py test apps.common apps.gateway apps.patients apps.doctors apps.appointments apps.billing apps.notifications apps.pharmacy apps.lab apps.hr apps.dashboard

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down -v

k8s-dev:
	kubectl apply -k k8s/overlays/dev

k8s-staging:
	kubectl apply -k k8s/overlays/staging

k8s-prod:
	kubectl apply -k k8s/overlays/production

helm-dev:
	helm upgrade --install hms ./helm/hospital-hms -f ./helm/hospital-hms/values/dev.yaml -n hms-dev --create-namespace
