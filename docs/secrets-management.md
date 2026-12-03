# Secrets

In the private repository, secrets are encrypted with SOPS and age, or with Sealed Secrets for the older ones. This public copy contains only placeholders named `*.example.yaml`.

## Create a secret

```bash
cp apps/<app>/02-secret.example.yaml apps/<app>/02-secret.sops.yaml
# fill in the values, then encrypt before committing
sops -e -i apps/<app>/02-secret.sops.yaml
```

Reference the `.sops.yaml` file in `kustomization.yaml`. Flux decrypts it with the key in `flux-system/sops-age`.

## Edit

```bash
sops apps/<app>/02-secret.sops.yaml
```

## Restore the key on a new cluster

```bash
kubectl create secret generic sops-age --namespace=flux-system \
  --from-file=age.agekey=/path/to/keys.txt
```

The age private key must be kept outside the repository.
