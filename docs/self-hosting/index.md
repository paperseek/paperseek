# Run PaperSeek yourself

PaperSeek Community bundles the search engine, Vue Web UI, local SQLite storage, bibliometrics, citation maps, CLI, HTTP API, and experimental review editor into a self-hosted application. Deploy it directly via `pip` or run a persistent container with Docker Compose.

> For a guided first search on a local machine, start with the [Local quick start](../get-started/local.md).

## Option 1: Python package installation

Requires **Python 3.12 or newer**. The published wheel includes the prebuilt Web UI; Node.js is required only when building frontend source code. *(On Intel-based Macs, `cryptography` lacks prebuilt wheels and requires a Rust toolchain during `pip install`; Docker Compose avoids that build dependency.)*

```sh
python -m pip install "paperseek==1.2.0rc2"
paperseek serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) and configure a model connection under **Settings → Model service**.

### Install from a repository checkout

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

When installing from a development checkout without prebuilt frontend assets, build `web/` first following the [Contributing guide](../developers/contributing.md).

## Option 2: Docker Compose {#docker-compose}

Clone the repository and start the service using `compose.yaml`:

::: code-group
```sh [macOS / Linux]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.2.0-rc2 docker compose up -d
```
```powershell [Windows PowerShell]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.2.0-rc2"
docker compose up -d
```
:::

- **Port binding & persistent volume:** Compose publishes **`127.0.0.1:8765`** on the host by default (`PAPERSEEK_PORT` changes the host port while the container listens on `8765`) and stores the SQLite database, artifacts, ranking tables, and encrypted keys in the `paperseek-data` named volume.
- **Environment defaults:** Edit `.env` prior to starting to preconfigure `PAPERSEEK_LLM_*` or data-source keys, proxy URLs, or host bindings.
- **Connecting to Ollama on the Docker host:** Set the Ollama Base URL to `http://host.docker.internal:11434/v1` (with `OLLAMA_HOST=0.0.0.0` on the host if required).

Container lifecycle commands:

```sh
docker compose logs -f paperseek
docker compose stop
docker compose start
```

`docker compose down` stops and removes containers while retaining the `paperseek-data` volume. Passing `--volumes` deletes the volume and all stored workspace data.

## Data directory and environment variables

- **Default data path:** Local Python installations store workspace files under `~/.paperseek/` (`~/.paperseek/paperseek.db`, `artifacts/`, `journal-metrics/`, and `credentials.master.key`). Override the database location with `--database /path/to/paperseek.db` or `PAPERSEEK_DATABASE`.
- **Directory integrity:** Saved API keys in `paperseek.db` are encrypted using `credentials.master.key` in the same directory. Keep the entire data directory together during backups or migrations, and exclude it from version control or public file shares.
- **Environment loading:** Docker Compose loads `.env` automatically. Direct `paperseek serve` and `paperseek search` commands read the active process environment and do not load a `.env` file automatically — export variables through your shell or service manager, or configure connections in Web **Settings**.

## Separating the API server and worker

By default, `paperseek serve` starts an embedded worker inside the same process. For external process supervision (such as `systemd`), pass `--no-worker` to `serve` and start `paperseek worker` against the same SQLite database:

```sh
paperseek serve --database /srv/paperseek/paperseek.db --no-worker
paperseek worker --database /srv/paperseek/paperseek.db
```

Always include `--no-worker` on `serve` when running a dedicated `paperseek worker` process so two workers do not compete unintentionally.

## Network access and reverse proxies {#network-access}

Community is a single-workspace application without built-in user authentication and binds to **`127.0.0.1`** by default.

When exposing PaperSeek beyond localhost (`--host 0.0.0.0` on the CLI, or `PAPERSEEK_HOST=0.0.0.0` in `.env`), enforce network access controls or reverse-proxy authentication (such as HTTP Basic Auth, SSO, or a private VPN) — all visitors share the same settings, saved credentials, and history.

### Configuring allowed host names (`PAPERSEEK_ALLOWED_HOSTS`)

Because Community has no login gate, the server validates browser requests against cross-site and DNS-rebinding attacks:

1. **Origin verification:** State-changing browser requests originating from another website are rejected with **HTTP 403** (`cross_site_request`). Non-browser HTTP clients (such as CLI tools or scripts) are unaffected.
2. **Host header allowlist:** By default, the server answers to `localhost` and IP literals (such as `127.0.0.1` or `192.168.1.20`). Requests under any other domain or machine hostname return **HTTP 421** (`host_not_allowed`) unless listed in `PAPERSEEK_ALLOWED_HOSTS`:

::: code-group
```sh [macOS / Linux]
PAPERSEEK_ALLOWED_HOSTS=papers.example.org,my-workstation.local paperseek serve --host 0.0.0.0
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_ALLOWED_HOSTS = "papers.example.org,my-workstation.local"
paperseek serve --host 0.0.0.0
```
:::

For Docker Compose, set `PAPERSEEK_ALLOWED_HOSTS=papers.example.org` in `.env` and restart the service. Multiple host names are comma-separated (`*` accepts any host header when access is already protected by an upstream proxy).

### Reverse-proxy requirements (Nginx, Caddy, Traefik)

- Serve the Web UI and `/api/v1` from the **same scheme, host, and port**.
- List the public domain in `PAPERSEEK_ALLOWED_HOSTS`.
- Forward the original `Host` header (including any non-default port).
- When terminating TLS at the proxy, forward `X-Forwarded-Proto: https` and configure Uvicorn's `FORWARDED_ALLOW_IPS` to trust the proxy address.

## Optional tools for search attachment parsing {#attachment-tools}

PaperSeek bundles `LiteParse` (native `PDFium` + `Tesseract` bindings) and pure-Python `.docx` / `.xlsx` readers, so digital PDFs, Word `.docx`, Excel `.xlsx`, and plain-text / bibliographic attachments parse with no extra system packages. Two optional system packages expand local format coverage without adding background processes or idle memory:

- **`LibreOffice` (`soffice`):** Converts `.pptx`, `.ppt`, `.doc`, `.xls`, `.odt`, `.odp`, `.ods`, and `.rtf` attachments to PDF on demand inside an isolated temporary profile (for example, `apt-get install --no-install-recommends libreoffice-writer-nogui libreoffice-impress-nogui libreoffice-calc-nogui` on Debian/Ubuntu, or `brew install --cask libreoffice` on macOS). If `soffice` is installed outside `PATH` and standard system directories, set `PAPERSEEK_LIBREOFFICE_PATH`.
- **Tesseract language data (`tessdata`):** Enables OCR for scanned image-only PDFs and uploaded screenshots (for example, `apt-get install --no-install-recommends tesseract-ocr-eng tesseract-ocr-chi-sim`). If `tessdata` lives in a custom directory, set `PAPERSEEK_TESSDATA_PATH`.

## Backups and restoration

1. Stop `paperseek serve` (and any separate `paperseek worker` or Docker container) before copying files so pending SQLite writes complete cleanly.
2. Copy the complete data directory (`~/.paperseek/` or the `paperseek-data` volume), keeping `paperseek.db`, `artifacts/`, and `credentials.master.key` together.
3. Verify a restored backup in a separate path first by checking saved history, exports, and configured connections before replacing a production directory.

Continue with the [Configuration reference](../reference/configuration.md) or [Upgrade to 1.2.0-rc2](upgrade.md).
