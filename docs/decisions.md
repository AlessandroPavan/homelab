# Engineering decisions

## Single-node k3s instead of Docker Compose

Kubernetes costs more memory, but gives declarative reconciliation, health checks and the same APIs used in production. A single node means no high availability: this is accepted.

## Self-hosted Gitea as the GitOps source

Code, registry and CI stay under my control. The trade-off is a circular dependency: Flux reads from a Git server it deploys. Recovery therefore starts from a local clone.

## SOPS instead of Sealed Secrets

Sealed Secrets worked, but values could not be edited without the cluster. SOPS with age keeps files editable offline and diffs readable. Both coexist during migration.

## Cloudflare Tunnel instead of port forwarding

No router port is opened for public services and the home address is not published. The cost is a dependency on an external provider.

## Moving write-heavy data off the microSD card

**Problem**: I/O wait peaks on the card caused probe timeouts and Pod restarts.
**Action**: moved k3s, kubelet and Prometheus data to the SSD, guarded the mounts with systemd dependencies and adjusted probe timeouts.
**Remaining**: host Docker data is still on the card.

## Fitting the platform in 8 GB

- zram with zstd and a more aggressive Go garbage collector for k3s.
- Keycloak with bounded heap and local cache, since it has one replica.
- Reduced Prometheus cardinality.
- Grafana scaled to zero when not needed.
- Duplicate monitoring stack on host Docker removed.

Disabling the k3s cloud controller was evaluated and rejected, because it would also disable ServiceLB and with it ports 80 and 443.

## Upgrading Traefik for security advisories

Traefik moved from v3.3 to v3.7 together with the hardening flags recommended in the migration guide. A wrong certificate resolver name found on some routes was also corrected.

## Service links and environment collisions

A Service called `actual` made Kubernetes inject `ACTUAL_PORT=tcp://...`, which the server read as its own port setting and failed. Service links are disabled for that Pod.

## Next steps

1. Off-site backup and a timed recovery test.
2. NetworkPolicies and forward-auth SSO.
3. SHA-pinned application images.
4. Manifest validation and secret scanning in CI.
5. External heartbeat for node failure.
6. Migration of the CI runner off host Docker.
