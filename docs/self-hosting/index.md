# Run PaperSeek yourself

PaperSeek Community packages the search engine, Vue Web UI, local SQLite history, bibliometrics, citation maps, CLI, HTTP API, and experimental review editor into one self-hosted application. Run it directly with Python or deploy a persistent container with Docker Compose.

Just want a guided first run? Follow the [5-minute local quick start](../get-started/local.md).

## Option 1: Install the Python package

Requires **Python 3.12 or newer**. The published wheel bundles the built Web UI — Node.js is only needed when editing frontend source code. *(Note: Intel-based Macs lack prebuilt `cryptography` wheels and require a Rust toolchain for `pip install`; Docker Compose avoids that requirement.)*

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) and add your model connection under **Settings → Model APIs**.

### Install from a Git checkout

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

If you are building from a development branch where prebuilt frontend assets aren't present, follow the [Contributing guide](../developers/contributing.md) to build `web/` first.

## Option 2: Docker Compose {#docker-compose}

Clone the repository and start the included `compose.yaml`:

::: code-group
```sh [macOS / Linux]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.0.0 docker compose up -d
```
```powershell [Windows PowerShell]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.0.0"
docker compose up -d
```
:::

- **Ports & persistence:** By default Compose publishes **`127.0.0.1:8765`** on the host (`PAPERSEEK_PORT` changes the host port while the container listens on `8765`) and persists all SQLite data, artifacts, ranking tables, and encrypted keys inside the `paperseek-data` named volume.
- **Preconfiguring `.env`:** Edit `.env` before starting if you want default `PAPERSEEK_LLM_*` or source keys, a proxy pool, or custom host bindings.
- **Connecting to Ollama on the Docker host:** Point your Ollama Base URL to `http://host.docker.internal:11434/v1`.

Everyday container commands:

```sh
docker compose logs -f paperseek
docker compose stop
docker compose start
```

`docker compose down` stops and removes the container while keeping `paperseek-data`. Avoid `docker compose down --volumes` unless you intend to wipe your saved database and keys.

## Data directory and environment variables

- **Default data location:** Local Python installs store data under `~/.paperseek/` (database file `~/.paperseek/paperseek.db`, `artifacts/`, `journal-metrics/`, and `credentials.master.key`). Pass `--database /path/to/paperseek.db` or set `PAPERSEEK_DATABASE` to relocate it.
- **Keep the directory together:** Saved API keys in the database are encrypted with `credentials.master.key` in the same folder — always back up and move the entire folder as one unit, and keep it out of Git repositories or public shares.
- **How `.env` is loaded:** Docker Compose reads `.env` automatically. When running `paperseek serve` or `paperseek search` directly on the host, export environment variables in your shell or `systemd` unit (or configure models and keys directly in the Web UI **Settings**).

## Running separate API and worker processes

By default, `paperseek serve` runs an embedded background worker in the same process — ideal for laptops and single-container setups. If you prefer separate process supervision, pass `--no-worker` to the web server and point `paperseek worker` at the same SQLite database:

```sh
paperseek serve --database /srv/paperseek/paperseek.db --no-worker
paperseek worker --database /srv/paperseek/paperseek.db
```

Make sure `--no-worker` is set on `serve` whenever an external worker is running so you don't run two workers unintentionally.

## Network access and reverse proxies {#network-access}

Community is a single-workspace app without user login, so it binds to **`127.0.0.1`** by default.

If you expose PaperSeek on a LAN or behind a reverse proxy (`--host 0.0.0.0` on the CLI, or `PAPERSEEK_HOST=0.0.0.0` in `.env`), put authentication (such as reverse-proxy basic auth / SSO or a private VPN like Tailscale) in front of it — anyone who can reach the URL shares its settings, saved keys, and history.

### Allowing custom host names (`PAPERSEEK_ALLOWED_HOSTS`)

To protect local users from DNS-rebinding and cross-site attacks when there is no login screen, PaperSeek checks incoming browser requests:

1. **Same-origin browser writes:** State-changing browser requests from another website origin are rejected with **HTTP 403** (`cross_site_request`). Non-browser API scripts aren't affected.
2. **Host header check:** Out of the box, PaperSeek accepts `localhost` and raw IP addresses (such as `127.0.0.1` or `192.168.1.20`). Requests arriving under any other domain or machine name return **HTTP 421** (`host_not_allowed`) until you allow that name in `PAPERSEEK_ALLOWED_HOSTS`:

::: code-group
```sh [macOS / Linux]
PAPERSEEK_ALLOWED_HOSTS=papers.example.org,my-workstation.local paperseek serve --host 0.0.0.0
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_ALLOWED_HOSTS = "papers.example.org,my-workstation.local"
paperseek serve --host 0.0.0.0
```
:::

With Docker Compose, add `PAPERSEEK_ALLOWED_HOSTS=papers.example.org` to `.env` and restart. Separate multiple host names with commas (setting `*` accepts any host header on deployments already gated by an external proxy).

### Reverse-proxy checklist (Nginx, Caddy, Traefik)

- Serve the Web UI and `/api/v1` under the **exact same scheme, host, and port**.
- Add the public domain to `PAPERSEEK_ALLOWED_HOSTS`.
- Forward the original `Host` header (including any non-standard port).
- When terminating HTTPS at the proxy, forward `X-Forwarded-Proto: https` and configure Uvicorn's `FORWARDED_ALLOW_IPS` to trust your proxy's IP.

## Backing up and restoring

1. Stop `paperseek serve` (and any separate `paperseek worker` or Docker container) so SQLite writes settle cleanly.
2. Copy the entire data directory (`~/.paperseek/` or the `paperseek-data` volume), keeping `paperseek.db`, `artifacts/`, and `credentials.master.key` together.
3. To test a backup, start PaperSeek against the copied directory in a temporary location and verify history, results, and saved connections before replacing a live folder.

Continue with the [Configuration reference](../reference/configuration.md) or the [Upgrade to 1.0.0 guide](upgrade.md).
