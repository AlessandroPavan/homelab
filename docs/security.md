# Security

## Secrets

| Mechanism | Use |
|---|---|
| SOPS + age | Current standard. Only `data` and `stringData` are encrypted, so diffs stay readable |
| Sealed Secrets | Older secrets, migrated over time |
| `.gitignore` rules | Block the plaintext `*-secret.yaml` naming pattern and key files |

Flux decrypts SOPS files when applying them. The age private key is not in the repository and is included in the encrypted backup.

## Controls in place

- No inbound port is needed for public services: the tunnel is outbound.
- Explicit allowlist of public hostnames.
- Dedicated ServiceAccounts for the components that call the Kubernetes API: Dozzle and Homepage have read-only ClusterRoles.
- Grafana configured for OIDC login through Keycloak, with role mapping.
- Non-root execution and no privilege escalation where supported, for example Homepage.
- Renovate for updates, including security releases.

## Known limitations

Security posture is documented honestly, including the gaps:

| Limitation | Reason or next step |
|---|---|
| Privileged containers for disk and LAN monitoring | They need raw device and network access |
| `hostPath` volumes | Accepted on a single node; limits isolation |
| No NetworkPolicies | Planned, starting from PostgreSQL |
| SSO is not applied to every internal tool | Planned through a forward-auth middleware |
| Some images use moving tags | Move to SHA tags or digests |
| No automated manifest or secret scanning in CI | Add kubeconform and gitleaks |
