# Operations

## Deploy a change

```bash
git switch -c feat/my-change
make build
make diff
git commit -am "feat(app): describe the change"
# merge to main: Flux applies it
```

## Add an application

1. Create `apps/<name>/` with a namespace, workload, service and route.
2. Set resource requests, limits and probes.
3. Add secrets as `*.sops.yaml`.
4. Add the directory to `apps/kustomization.yaml` and run `make build`.

## Check the state

```bash
kubectl get kustomizations,helmreleases -A
kubectl get pods -A | grep -vE 'Running|Completed'
kubectl top nodes
kubectl top pods -A --sort-by=memory
```

## Force a reconcile

```bash
kubectl annotate --overwrite gitrepository homelab -n flux-system \
  reconcile.fluxcd.io/requestedAt="$(date +%s)"
kubectl annotate --overwrite kustomization homelab -n flux-system \
  reconcile.fluxcd.io/requestedAt="$(date +%s)"
```

## Troubleshooting

| Symptom | First checks |
|---|---|
| Change not applied | `kubectl describe kustomization homelab -n flux-system` |
| Secret cannot be decrypted | `sops-age` in `flux-system`, recipients in `.sops.yaml` |
| Pod stuck pulling an image | Tag, registry availability, arm64 support |
| Probe timeouts | I/O wait on the host, then CPU limits |
| Certificate error | Traefik logs, resolver name, DNS token |
| Memory pressure | `kubectl top pods -A`, then zram usage |

## Secrets

See the [secrets guide](secrets-management.md). Never commit a decrypted file. If a credential is committed by mistake, rotate it: removing it in a later commit does not remove it from history.
