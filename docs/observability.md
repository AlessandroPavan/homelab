# Observability

| Question | Tool |
|---|---|
| Is the cluster healthy? | Prometheus, kube-state-metrics, node-exporter |
| Is the service reachable? | Uptime Kuma |
| Are the disks healthy? | Scrutiny (SMART) |
| What is in the logs? | Dozzle |
| Did the deployment fail? | Flux notification controller |
| What is on the network? | NetAlertX |

## Prometheus on 8 GB of RAM

- Retention of 7 days and 10 GiB.
- Scraping of components that k3s embeds in one binary is disabled, which removes permanent false alerts.
- High-cardinality API server and kubelet histograms are dropped, together with the default rules that depend on them. The manifest comments record these as about half of Prometheus memory.
- The TSDB lives on the SSD through a static volume.
- Probe timeouts are tuned for I/O latency peaks.

## Alerting

Alertmanager groups alerts and sends them to a dedicated Telegram topic. A custom rule reports containers stuck for 15 minutes on image or configuration errors, earlier than the default one-hour rule. `Watchdog` and `InfoInhibitor` go to a null receiver. Flux errors go to a separate topic.

Grafana dashboards are stored as JSON in Git and loaded by the sidecar. Grafana is currently scaled to zero to save memory; Prometheus and alerting do not depend on it.

## Custom notifier

[`notifier.py`](../apps/media/notifier/notifier.py) receives Jellyfin webhooks, groups episodes by series and sends one Telegram message with the poster. It uses only the Python standard library, runs on a stock image and has a 96 MiB memory limit. It includes a health endpoint, a debounce window and a maximum wait.

## Limitations

Metrics and alerting run on the node they monitor, so a full node failure also stops them. An external heartbeat is the next step.
