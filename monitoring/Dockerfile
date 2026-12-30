# The monitoring services with their config baked in, one stage per service.
# Mounting it instead would let any checkout on the self-hosted runner (CI for
# another branch, say) change the config production is using.

FROM prom/prometheus:v3.17.0 AS prometheus
COPY prometheus/prometheus.yml /etc/prometheus/prometheus.yml

FROM grafana/loki:3.7.11 AS loki
COPY loki/loki.yml /etc/loki/loki.yml

FROM grafana/alloy:v1.23.0 AS alloy
COPY alloy/config.alloy /etc/alloy/config.alloy

# Dashboards stay out of /var/lib/grafana: the data volume there would hide them.
FROM grafana/grafana:13.3.3 AS grafana
COPY grafana/provisioning /etc/grafana/provisioning
COPY grafana/dashboards /etc/grafana/dashboards
