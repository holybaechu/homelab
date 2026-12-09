# homelab

A single-node Kubernetes cluster on Talos Linux that runs my self-hosted services 24/7. Everything from the node to the apps is declared in this repository: OpenTofu provisions the infrastructure and Flux keeps the cluster in sync with Git.

## Highlights

- **Git is the source of truth.** OpenTofu manages the Talos node and the backup buckets; Flux reconciles everything under `kubernetes/`.
- **Secure access.** Traefik and cert-manager serve HTTPS, Headscale (self-hosted Tailscale) provides remote access, and Authentik handles SSO.
- **No secrets in Git.** 1Password Connect and the 1Password Operator supply credentials; the repository only stores references.
- **Backups that are tested.** K8up (restic) backs up to Backblaze B2 and Scaleway. CI restores real SQLite and PostgreSQL 14/18 backups whenever the backup code changes.
- **Checked on every change.** GitHub Actions validates the OpenTofu configs, Kubernetes and K8up schemas, and the Talos config. Renovate keeps versions current.

## Services

| Area | Services |
| --- | --- |
| Photos & files | Immich, OpenCloud, Collabora |
| Network | AdGuard Home, Cloudflare DDNS, Headscale |
| Identity | Authentik |
| Tools | Zipline, qBittorrent |

## Repository layout

```
infra/talos/                  Talos node (OpenTofu)
infra/backup/                 Backup buckets on Backblaze B2 and Scaleway (OpenTofu)
kubernetes/clusters/homelab/  Flux entry point and cluster-wide settings
kubernetes/platform/          Controllers: Traefik, cert-manager, K8up, NVIDIA, local-path, 1Password
kubernetes/identity/          Authentik and Headscale
kubernetes/access/            Tailnet gateway
kubernetes/apps/              Self-hosted applications
kubernetes/backup/            Backup schedules and capture scripts
tests/                        Backup, restore and policy tests
scripts/talos-preflight       Safety checks before changing the node
```

## Tooling

Tool versions are pinned in `mise.toml`. See `AGENTS.md` for the conventions this repository follows.
