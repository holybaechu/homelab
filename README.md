# homelab

OpenTofu configures a single Talos Linux node and a Backblaze B2 bucket. Flux reconciles the Kubernetes workloads with Git. The repository stores 1Password references. Connect and the 1Password Operator supply credentials to workloads.

## Services

| Area | Services |
| --- | --- |
| Photos and files | Immich, BoxBox, [U_E mirror](https://ue.hchu.me/) |
| Network | AdGuard Home, Cloudflare DDNS, Headscale |
| HTTPS and sign-in | Traefik, cert-manager, Authentik, Pocket ID |
| Tools | Zipline, qBittorrent |
| Monitoring | [Grafana](https://metrics.hchu.me), Prometheus, Alertmanager |
| Backups | K8up and restic |

## Monitoring

Connect to the tailnet and sign in to Grafana with the owner's Authentik account.
Grafana opens [Homelab overview](kubernetes/monitoring/homelab-overview.json).
Select a service to open its Kubernetes workload. The checks run every 30
seconds inside the cluster. HTTPS probes reach Traefik at the node IP. They
skip public DNS and do not sign in or transfer files. **Unknown** means the
probe result is missing or at least 90 seconds old.

The links at the top keep the selected time range. Open a dashboard directly
to use its default range.

| Dashboard | Default | What to look for |
| --- | --- | --- |
| [Traffic & Performance](kubernetes/monitoring/homelab-traffic.json) | 24 hours | Select a backend to filter request rates, slow requests and throughput. Totals include probes and exclude requests rejected before routing. Check scrape coverage before comparing totals. |
| [GitOps & Deployments](kubernetes/monitoring/homelab-gitops.json) | 7 days | Compare each layer with the revision Flux fetched from `main`. Follow a commit to GitHub or a deployment to its workload. Deployment changes include scaling. |
| [Storage & Backups](kubernetes/monitoring/homelab-storage.json) | 14 days | Compare K8up results with disk usage. System (`/var`) and Data (`/var/mnt/homelab`) share one SSD. Local-path claims report requested capacity only. |

Select a backup repository to see completed K8up runs and their ages in hours.
The dashboard flags the last success as overdue after 26 hours for daily backups
and 8 days for weekly integrity checks. A newer failure takes priority. Test a
restore to confirm recovery.

When changing a check, update its [probe module](kubernetes/monitoring/blackbox.yaml),
scrape target and matching `homelab:app_check:info` rule in the
[monitoring stack](kubernetes/monitoring/stack.yaml). Keep the expected K8up
schedules and Flux resources in the stack in sync with Git. Update the
expected deployment and scrape counts on the overview when they change.

Prometheus reaches [Traefik metrics](kubernetes/monitoring/traefik.yaml) over
HTTPS through a pod host alias. Keep the route restricted to the pod CIDR.
New charts accumulate history from the first scrape.

Use Explore with the Prometheus data source for metrics and the Alertmanager
data source for local alerts.

Alertmanager sends notifications as follows. Other alerts stay in Grafana.

| Alert | Destination |
| --- | --- |
| `severity: critical` | Pushover emergency, repeated every minute for an hour until acknowledged |
| Other `Homelab*` alerts | Pushover normal priority |
| `Watchdog` | Healthchecks.io ping about every 5 minutes |

A failed app check is critical after 3 minutes. Apps scaled to zero, such as during
offline backups, get 15 minutes.

Healthchecks.io reports a dead node, lost internet or a broken alert pipeline when
pings stop. Set its check to a 5-minute period and 10-minute grace, and give it its
own emergency-priority Pushover integration. Allow Pushover to bypass Do Not
Disturb on the phone.

The Pushover item in 1Password needs the fields `user-key` and `api-token`. The
Healthchecks item needs `ping-url`. Keep the labels ASCII because the Operator
drops other characters when it creates Secret keys.

Prometheus keeps up to 15 days of history on local storage with a 30 GB
retention target. Grafana loads dashboards and data sources from ConfigMaps
at startup. Keep custom dashboards in Git because UI changes are ephemeral.

## File storage and recovery

BoxBox uses the existing `opencloud-data` claim and the `b2-opencloud` backup schedule. Personal files live in `boxbox/personal`. Downloads, Public and Shared mount the original project directories read-only. qBittorrent still writes to Downloads and Public.

Before restoring, suspend the apps Flux Kustomization and stop BoxBox, qBittorrent and the U_E mirror. Restore the `opencloud-data` tree from the same offline snapshot, preserving UID and GID 1000. Restore `boxbox/state/shares.json` to keep share URLs. An older snapshot can revive revoked links and sessions. Review shares and rotate the BoxBox JWT secret in 1Password before restarting after a rollback. Resume Flux and verify sign-in, the short link and a U_E download.

The original personal files, `opencloud-config` and `collabora-proof-key` remain for rollback. Before reverting to OpenCloud, reconcile newer personal files and review the old public shares while ingress is disabled.

## Pocket ID sign-in

Pocket ID at [id.hchu.me](https://id.hchu.me) accepts passkeys only. Register at least two.
To register the first passkey, or to recover after losing them all, create a login link that works for 60 minutes:

```sh
kubectl -n identity annotate pocketiduser holybaechu pocketid.internal/generate-login-code=true
kubectl -n identity get secret holybaechu-login-code -o go-template='{{.data.url | base64decode}}{{"\n"}}'
```

Keep the hostname, the encryption key in 1Password and the `pocket-id` volume together. Passkeys stop working if the hostname changes, and a restored database needs its original key.

## U_E mirror

Zipline redirects [l.hchu.me/U_E](https://l.hchu.me/U_E) to the [U_E mirror](https://ue.hchu.me/). The original view-only share remains available through its direct URL.

Edit [the release data](web/ue/src/releases.ts) when packs change. From `web/ue`, run `npm ci` and `npm run dev` to preview the page. Run `npm run build` and commit `dist/index.html` with the source changes. CI checks that the HTML matches the Astro build.

Flux packages the HTML and `public/` files into two ConfigMaps. Keep their names stable so Kubernetes can refresh the mounted files without interrupting downloads. Nginx configuration changes still trigger a rollout.

## Repository layout

| Path | Contents |
| --- | --- |
| `infra/talos/` | Node configuration and disk safeguards |
| `infra/backup/` | Backup bucket and runtime credentials |
| `scripts/` | Talos disk preflight and upgrade commands |
| `kubernetes/bootstrap/` | Flux controllers and strict substitution settings |
| `kubernetes/clusters/homelab/` | Cluster settings, 1Password references, namespaces, chart sources, and [Flux dependencies](kubernetes/clusters/homelab/reconciliation.yaml) |
| `kubernetes/platform/` | Controllers, storage, 1Password, certificates, and Traefik middleware |
| `kubernetes/identity/` | Authentik, Pocket ID and Headscale |
| `kubernetes/monitoring/` | Monitoring stack and private Grafana route |
| `kubernetes/access/` | Tailnet gateway |
| `kubernetes/apps/` | Application workloads, configuration, and volume claims |
| `kubernetes/backup/` | Backup schedules, capture scripts, and recovery watchdog |
| [`web/ue/`](web/ue/) | U_E mirror page and assets. The [web server](kubernetes/apps/ue/) mounts only the pack directory from `opencloud-data` read-only at `files/`. |
| `tests/` | Storage, access, application configuration, and backup tests |

## Validation

[Validate](.github/workflows/validate.yml) checks OpenTofu, renders the Flux layers, and validates native Kubernetes and K8up resources on pull requests and pushes to `main`. To render the Talos machine configuration in temporary state, run the workflow manually with `talos` enabled.

[Backup](.github/workflows/backup.yml) tests admission policy, capture recovery, and restores with SQLite, restic, and PostgreSQL on pull requests that change backup manifests, scripts, tests, the cluster settings, or the workflow.

See [mise.toml](mise.toml) for pinned tools and [AGENTS.md](AGENTS.md) for repository conventions and node maintenance.
