# homelab

OpenTofu configures a single Talos Linux node and a Backblaze B2 bucket. Flux reconciles the Kubernetes workloads with Git. The repository stores 1Password references. Connect and the 1Password Operator supply credentials to workloads.

## Services

| Area | Services |
| --- | --- |
| Photos and files | Immich, OpenCloud, Collabora |
| Network | AdGuard Home, Cloudflare DDNS, Headscale |
| HTTPS and sign-in | Traefik, cert-manager, Authentik |
| Tools | Zipline, qBittorrent |
| Backups | K8up and restic |

## Repository layout

| Path | Contents |
| --- | --- |
| `infra/talos/` | Node configuration and disk safeguards |
| `infra/backup/` | Backup bucket and runtime credentials |
| `scripts/` | Talos disk preflight and upgrade commands |
| `kubernetes/bootstrap/` | Flux controllers and strict substitution settings |
| `kubernetes/clusters/homelab/` | Cluster settings, 1Password references, namespaces, chart sources, and [Flux dependencies](kubernetes/clusters/homelab/reconciliation.yaml) |
| `kubernetes/platform/` | Controllers, storage, 1Password, certificates, and Traefik middleware |
| `kubernetes/identity/` | Authentik and Headscale |
| `kubernetes/access/` | Tailnet gateway |
| `kubernetes/apps/` | Application workloads, configuration, and volume claims |
| `kubernetes/backup/` | Backup schedules, capture scripts, and recovery watchdog |
| `tests/` | Storage, access, application configuration, and backup tests |

## Validation

[Validate](.github/workflows/validate.yml) checks OpenTofu, renders the Flux layers, and validates native Kubernetes and K8up resources on pull requests and pushes to `main`. To render the Talos machine configuration in temporary state, run the workflow manually with `talos` enabled.

[Backup](.github/workflows/backup.yml) tests admission policy, capture recovery, and restores with SQLite, restic, and PostgreSQL on pull requests that change backup manifests, scripts, tests, the cluster settings, or the workflow.

See [mise.toml](mise.toml) for pinned tools and [AGENTS.md](AGENTS.md) for repository conventions and node maintenance.
