## Local development

```
make dev
```

Generates self-signed certs in `dev-certs/` on first run, then starts the
stack. Navigate to `https://localhost` (accept the self-signed cert). Backend
code in `src/` hot-reloads; `make dev-down` stops everything.

## Monitoring

Prometheus scrapes the backend's `/metrics` every 15s. Alloy ships every
container's logs (nginx JSON access log, backend, telemetry events) to Loki.
Both keep 90 days of data.
Grafana is at https://saul.sh/dashboard/ (log in as `admin`) and opens on the
**saul.sh** dashboard; **Machine** shows the host's CPU, memory and disk. Both
are defined in `monitoring/grafana/dashboards/`.
Locally, `make dev` serves it at https://localhost/dashboard/ (`admin` / `admin`).

The production admin password comes from the `GRAFANA_ADMIN_PASSWORD` repo
secret (deploys fail without it). It is only applied the first time Grafana
starts; change it in Grafana's UI after that.

## Production

`make prod` (the deploy workflow does the equivalent on push to `main`).
