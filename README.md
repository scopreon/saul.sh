## Local development

```
make dev
```

Generates self-signed certs in `dev-certs/` on first run, then starts the
stack. Navigate to `https://localhost` (accept the self-signed cert). Backend
code in `src/` hot-reloads; `make dev-down` stops everything.

## Production

`make prod` (the deploy workflow does the equivalent on push to `main`).
