# GitOps and CI

## Reconciliation

| Setting | Value |
|---|---|
| Source polling | every minute |
| Kustomization interval | 5 minutes |
| `prune` | enabled: resources removed from Git are removed from the cluster |
| `wait` | enabled: readiness is part of a successful reconcile |
| Decryption | SOPS with an age key stored in the cluster |

A change is validated with `make build`, reviewed with `make diff`, merged to `main` and applied by Flux. A rollback is a `git revert`.

The Kustomize tree has three levels: root, `cluster/` or `apps/`, and the individual component. Adding an application means adding a directory and one line in `apps/kustomization.yaml`.

`configMapGenerator` is used where configuration should trigger a rollout: the content hash changes the ConfigMap name, so Pods restart on every edit. This covers the dashboard, the notifier script and the Grafana dashboards.

`kube-prometheus-stack` is installed with a Flux `HelmRelease` pinned to an exact chart version.

## Dependency updates

Renovate runs as a CronJob twice a day and opens pull requests on Gitea. The policy includes:

- third-party image tags and Helm charts tracked by version;
- custom version schemes for LinuxServer, Scrutiny and Docker-in-Docker tags;
- major upgrades of databases and Keycloak disabled, because they need a manual migration;
- my own images excluded, since they follow a branch tag.

## Application CI

My applications live in separate repositories and are built by Gitea Actions:

```mermaid
flowchart LR
  push[Push] --> tests[Tests where defined]
  tests --> build[Buildx image build]
  build --> reg[Gitea registry]
  reg --> pod[k3s workload]
```

Images are tagged with the short commit SHA and an environment tag (`edge` or `develop`). The Impostor Game backend runs `mvn clean verify` before the image is built.

Deployments reference the moving environment tag, so a new image is not recorded as a Git change in this repository. Moving to SHA-pinned images is the natural next step.
