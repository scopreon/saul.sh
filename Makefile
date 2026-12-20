.PHONY: lint format test add-pre-commit uv-export dev dev-down prod dev-certs

DEV  = docker compose -f docker-compose.yaml -f docker-compose.dev.yaml
PROD = docker compose -f docker-compose.yaml -f docker-compose.prod.yaml

lint:
	uv run ruff check .
	uv run mypy .

format:
	uv run ruff format .
	uv run ruff check --fix .
	
test:
	uv run pytest -q

add-pre-commit:
	uv run pre-commit install

uv-export:
	uv export --format requirements.txt > ./requirements.txt
  
dev: dev-certs
	$(DEV) up --build

dev-down:
	$(DEV) down

prod:
	$(PROD) build --pull
	$(PROD) up -d --remove-orphans frontend backend

dev-certs: dev-certs/server.crt

dev-certs/server.crt:
	mkdir -p dev-certs
	openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
		-keyout dev-certs/server.key -out dev-certs/server.crt -subj "/CN=localhost"
	chmod 644 dev-certs/server.key
