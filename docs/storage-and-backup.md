# Storage and backup

## Storage

Persistent data uses static PersistentVolumes with `Retain`, mapped to known paths on the SSD or HDD. This makes backups simple and prevents data loss when a claim is deleted, but ties workloads to the node.

Workloads with a single writer, such as Gitea and Jellyfin, use the `Recreate` strategy. Where a container runs as non-root, an init container fixes ownership, since `hostPath` volumes do not apply `fsGroup`.

k3s and kubelet data are bind-mounted from the SSD. systemd `RequiresMountsFor` prevents k3s from starting on an empty directory if the disk is missing.

## Backup

A systemd timer runs Borg every night, with low CPU and I/O priority:

1. Check that source and destination disks are mounted, otherwise fail.
2. Dump PostgreSQL with `pg_dumpall` and reject an empty dump.
3. Export the Sealed Secrets and age keys, plus k3s configuration and state.
4. Create a compressed archive.
5. Remove the plaintext staging area, also on failure.
6. Prune to 7 daily, 4 weekly and 6 monthly archives.
7. Optionally report the outcome to an Uptime Kuma push monitor.

The backup script is installed on the host and is not yet part of the main branch.

## Recovery outline

1. Install the operating system, restore mounts and install k3s with the saved configuration.
2. Restore persistent data and encryption keys from Borg.
3. Install the Flux and Sealed Secrets controllers, then restore the Sealed Secrets and age keys.
4. Git itself runs in the cluster, so from a local clone apply only what Gitea needs: Traefik, PostgreSQL and Gitea. Decrypt any required SOPS file explicitly: `kubectl apply` alone would apply the ciphertext.
5. Restore PostgreSQL from the dump if its data directory is not usable.
6. Once Gitea is reachable, apply the Flux source and Kustomization and let Flux reconcile the rest.

This outline has not been tested end to end.

## Limitations

- The Borg repository is on a disk attached to the same machine: there is no off-site copy yet.
- A full recovery has not been rehearsed or timed.
- Media files are not backed up by design.
