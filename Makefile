.PHONY: check lint format test frontend-check add-pre-commit uv-export dev dev-down prod up-test

DEV  = docker compose -f docker-compose.yaml -f docker-compose.dev.yaml
PROD = docker compose -f docker-compose.yaml -f docker-compose.prod.yaml

# Everything the CI backend + frontend jobs run.
check: lint test frontend-check

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy .

format:
	uv run ruff format .
	uv run ruff check --fix .
	
test:
	uv run pytest -q

frontend-check:
	npx tsc -b
	npx eslint src/frontend/compile
	npx prettier --check src/frontend
	npm run build

add-pre-commit:
	uv run pre-commit install

uv-export:
	uv export --format requirements.txt > ./requirements.txt
  
dev: dev-certs/server.crt
	$(DEV) up --build

dev-down:
	$(DEV) down

prod:
	$(PROD) build --pull
	$(PROD) up -d --remove-orphans frontend backend prometheus grafana loki alloy

dev-certs/server.key:
	mkdir -p dev-certs
	openssl genpkey -algorithm RSA -out $@

dev-certs/server.crt: dev-certs/server.key
	yes '' | openssl req -new -x509 -key $< -out $@ -days 365

up-test: dev-certs/server.key dev-certs/server.crt
	docker compose -f docker-compose.yaml -f docker-compose.test.yaml up
