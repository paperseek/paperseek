# Run PaperSeek yourself

Community includes the search engine, Web UI, local history, citation maps, and experimental reviews. Choose a Python installation or a persistent Docker service.

Just want to try it out? The [local quick start](../get-started/local.md) walks through a first search step by step.

## Install the Python package

Requires **Python 3.12 or newer**. The package includes the built Web UI; Node.js is only needed when developing the frontend. Intel Macs have no prebuilt `cryptography` package, so installing there needs a Rust toolchain; Docker avoids that.

```sh
python -m pip install "paperseek==1.0.0b6"
paperseek serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Configure a model and data source in the application — the [local quick start](../get-started/local.md) shows these steps.

To install a checkout instead:

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

For a checkout without built Web assets, follow the [development setup](../developers/contributing.md) to build the frontend before packaging.

## Docker Compose

Use the repository's `compose.yaml`:

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.0.0-beta6 docker compose up -d
```

On PowerShell, replace `cp` with `Copy-Item`, then run `$env:PAPERSEEK_VERSION="1.0.0-beta6"; docker compose up -d`. Edit `.env` with your deployment defaults before starting.

Compose publishes **127.0.0.1:8765** by default; `PAPERSEEK_PORT` changes the host port while the container always uses 8765. The service listens on port **8765** and stores data in the `paperseek-data` volume. The command explicitly pins `1.0.0-beta6`, also the default in the supplied Compose file and `.env.example`. Prereleases do not update `latest`; change `PAPERSEEK_VERSION` deliberately when upgrading.

```sh
docker compose logs -f paperseek
docker compose stop
docker compose start
```

`docker compose down` keeps the named volume. Adding `--volumes` removes it and its saved data.

## Data and credentials

The default local database is `~/.paperseek/paperseek.db`. Use `--database` or `PAPERSEEK_DATABASE` to choose another path.

Keep the complete data directory together, including artifacts and the local credential encryption key. Do not put it in the source repository or a public file share. Submitted runtime credentials are handled separately from saved research content.

The CLI and local server read process environment variables. They do **not** automatically load a nearby `.env`; Docker Compose explicitly loads the file.

## Separate the API and worker

The default `serve` starts the worker for you. For process supervision, run both processes against the same database:

```sh
paperseek serve --database /srv/paperseek/paperseek.db --no-worker
paperseek worker --database /srv/paperseek/paperseek.db
```

Do not start an additional worker unintentionally by omitting `--no-worker`.

## Network access

The default server binds to loopback. Community is designed for a trusted local environment. Binding the CLI with `--host 0.0.0.0` or setting Compose's `PAPERSEEK_HOST=0.0.0.0` exposes it beyond your machine; add appropriate authentication and network controls before sharing access. Changing the listen address does not turn Community into a multi-user service.

Because there is no sign-in, the server checks where browser requests come from:

- A change requested by a page on another website is refused with HTTP 403. Programs that call the API without a browser, such as scripts, are not affected.
- The server answers to `localhost` and to IP addresses, such as `127.0.0.1` or `192.168.1.20`. A request under any other host name gets HTTP 421, because a hostile domain can be pointed at this machine.

To open PaperSeek under a host name, for example a reverse proxy's domain or this computer's name on the network, list the name in `PAPERSEEK_ALLOWED_HOSTS` and restart. Separate several names with commas. `*` accepts any name, which suits a deployment that is public anyway.

```sh
PAPERSEEK_ALLOWED_HOSTS=papers.example.org paperseek serve
```

On PowerShell, run `$env:PAPERSEEK_ALLOWED_HOSTS = "papers.example.org"` first. With Docker Compose, put the line in `.env`.

Behind a reverse proxy, PaperSeek sees the `Host` header the proxy sends. Let the proxy pass the original one (`proxy_set_header Host $http_host;` in nginx; Caddy and Traefik do so by default) and list that name. If the proxy sends an upstream name instead, such as a Compose service name, list that as well. Over plain HTTP, a page under a listed name counts as PaperSeek's own whatever its port.

## Back up

Stop the API and worker before copying the whole data directory or Docker volume. Restore into a separate location first and verify history, results, and artifacts before replacing a live installation.

Continue with [configuration](../reference/configuration.md) or the [1.0.0-beta6 migration guide](upgrade.md).
