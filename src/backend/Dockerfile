FROM python:3.13-slim AS base

# The installer requires curl (and certificates) to download the release archive
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates

# Download the latest installer
ADD https://astral.sh/uv/install.sh /uv-installer.sh

# Run the installer then remove it
RUN sh /uv-installer.sh && rm /uv-installer.sh

RUN cp /root/.local/bin/uv /usr/local/bin/uv && chmod 0755 /usr/local/bin/uv

ENV UV_PYTHON=/usr/local/bin/python3.13

COPY ./pyproject.toml ./uv.lock /app/
WORKDIR /app

ENV UV_LINK_MODE=copy

# Runtime dependencies only; dev tools (pytest, ruff, mypy, ...) live in the
# `dev` group and are added by the `test` stage below.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Bake the code into the image. Dev mounts ./src over this for hot reload.
COPY ./src/__init__.py /app/src/__init__.py
COPY ./src/backend /app/src/backend

RUN adduser --disabled-password --disabled-login myuser && chown -R myuser /app


# `docker compose run test`
FROM base AS test

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked && chown -R myuser /app/.venv
COPY ./tests /app/tests

USER myuser
CMD ["uv", "run", "--no-sync", "pytest", "tests"]


# Production. Last stage, so it's what a plain `docker build` produces.
FROM base AS prod

ENV BACKEND_PORT=8000
EXPOSE 8000/tcp

USER myuser
CMD ["uv", "run", "--no-sync", "python", "-m", "src.backend.main"]
