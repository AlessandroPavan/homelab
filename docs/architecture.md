# Architecture

## Hardware and host

| Component | Role |
|---|---|
| Raspberry Pi 5, 8 GB | Single Kubernetes node (control plane and workloads) |
| ~120 GB M.2 SSD, USB bridge | k3s and kubelet data, logs, databases, application data |
| 1 TB HDD | Media and Borg repository |
| microSD | Boot and root filesystem, remaining host Docker data |
| zram | Compressed swap |

Some workloads still run in Docker on the host, including the active CI runner.

k3s runs with its bundled Traefik disabled, so that the ingress controller is versioned and upgraded through Git. ServiceLB stays enabled and binds the Traefik ports on the node.

## Layers

1. **Host**: Debian 12, systemd timers, mounts, memory tuning.
2. **Cluster services**: k3s, CoreDNS, Flux, Traefik, Sealed Secrets.
3. **Platform services**: PostgreSQL, Keycloak, Gitea, Prometheus, cloudflared.
4. **Applications**: personal projects and self-hosted tools.

## Workloads

| Group | Workloads |
|---|---|
| Delivery | Gitea, Renovate, Flux controllers |
| Edge | Traefik, cloudflared |
| Identity and data | Keycloak, PostgreSQL, CouchDB |
| Monitoring | Prometheus, Alertmanager, kube-state-metrics, node-exporter, Uptime Kuma, Scrutiny, Speedtest Tracker, NetAlertX, Dozzle |
| My applications | Impostor Game (client and server), Kosbeaches (frontend and API), Calendar Filter, Jellyfin notifier |
| Self-hosted tools | Homepage, Actual Budget, Jellyfin, IT-Tools |

Three workloads are declared but scaled to zero: Grafana and RedisInsight, and the in-cluster CI runner.

## Shared PostgreSQL

Gitea and Keycloak share one PostgreSQL instance rather than running their own. This saves memory, at the cost of a shared failure domain.
