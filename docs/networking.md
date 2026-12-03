# Networking

| Path | Flow |
|---|---|
| LAN | client → internal DNS name → Traefik (TLS) → Service → Pod |
| Public | client → Cloudflare → outbound tunnel → cloudflared → Traefik → Service → Pod |

Most services exist only under `*.lab.example.com`, which resolves to a private address. Only hostnames explicitly listed in the cloudflared configuration are routed from the Internet; everything else ends in a catch-all `404`.

## Traefik

- Managed as plain manifests, with CRDs in Git.
- Routing through `IngressRoute`, and `IngressRouteTCP` with SNI for PostgreSQL.
- Wildcard certificates through ACME DNS-01 with the Cloudflare API, so internal services get publicly trusted certificates without being reachable from the Internet.
- Cross-namespace provider references restricted, strict TLS options and safe naming enabled, following the v3.7 migration guidance.

Public TLS terminates at Cloudflare. Traffic inside the tunnel is encrypted, and the last hop from cloudflared to Traefik is HTTP inside the cluster.

## Host networking

NetAlertX needs raw ARP access to scan the LAN, so it runs with `hostNetwork`. It is one of the few exceptions to the normal pod network.
