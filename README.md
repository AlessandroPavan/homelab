# Homelab: GitOps Kubernetes on a Raspberry Pi 5

A single-node **k3s** cluster that runs the services I use every day and hosts my own applications. The repository is the source of truth for the cluster: **Flux CD** reconciles it from a self-hosted Gitea, and secrets are stored encrypted in the private Git repository.

The interesting constraint is the hardware: 8 GB of RAM, one ARM board, no high availability. Much of the work documented here is about running a full platform (ingress, SSO, CI, monitoring, backups) within that budget.

> Internal hostnames in the documentation are shown as `*.lab.example.com`.

## At a glance

| Area | Implementation |
|---|---|
| Hardware | Raspberry Pi 5 (8 GB), M.2 SSD over USB, 1 TB HDD |
| Kubernetes | k3s on Debian 12, arm64, single node |
| GitOps | Flux CD + Kustomize, Helm through `HelmRelease` |
| Ingress | Traefik v3, wildcard TLS through ACME DNS-01 |
| Public exposure | Cloudflare Tunnel, 2 replicas, no inbound ports needed for it |
| Secrets | SOPS + age, with Sealed Secrets for older ones |
| Identity | Keycloak (OIDC) |
| Data | Shared PostgreSQL, static PersistentVolumes |
| Monitoring | Prometheus, Alertmanager, Grafana, Uptime Kuma, Scrutiny |
| CI and registry | Gitea Actions and Gitea container registry |
| Updates | Renovate, running in-cluster |
| Backup | Borg, daily, with database dumps and key export |

## Architecture

```mermaid
flowchart LR
  dev[Developer] -->|git push| gitea[Gitea]
  renovate[Renovate] -->|pull requests| gitea
  gitea -->|pulled every minute| flux[Flux CD]
  flux -->|decrypt and apply| k3s[k3s workloads]
  internet[Internet] --> cf[Cloudflare]
  cf <-->|outbound tunnel| cfd[cloudflared]
  lan[LAN clients] --> traefik[Traefik]
  cfd --> traefik
  traefik --> k3s
  k3s --> prom[Prometheus]
  prom --> am[Alertmanager]
  am --> tg[Telegram]
  flux -->|errors| tg
```

## Documentation

| Document | Content |
|---|---|
| [Architecture](docs/architecture.md) | Hardware, layers, workload inventory |
| [GitOps and CI](docs/gitops.md) | Delivery flow, repository layout, Renovate, image builds |
| [Networking](docs/networking.md) | Ingress, TLS, LAN and public paths |
| [Security](docs/security.md) | Secrets, hardening, known limitations |
| [Observability](docs/observability.md) | Metrics, alerts, notifications |
| [Storage and backup](docs/storage-and-backup.md) | Volumes, backup, recovery |
| [Operations](docs/operations.md) | Day-to-day runbook |
| [Engineering decisions](docs/decisions.md) | Trade-offs and problems solved |
| [Secrets guide](docs/secrets-management.md) | SOPS procedures |

## Repository layout

```text
.
├── kustomization.yaml   # root: cluster + apps
├── cluster/             # Flux and Traefik
├── apps/                # one directory per application
├── docs/
├── renovate.json        # update policy
└── Makefile             # validation helpers
```

## Quick commands

```bash
make build   # render the whole Kustomize tree locally
make diff    # compare the repository with the cluster
# normal deployments go through Flux
```

## About this copy

This is a sanitized snapshot of a private repository, published as a portfolio. Hostnames, addresses, identifiers and paths are replaced, encrypted secrets are replaced by `*.example.yaml` placeholders, and some personal workloads are omitted. Image references to the private registry are placeholders, so it is meant to be read and rendered, not deployed as is.
