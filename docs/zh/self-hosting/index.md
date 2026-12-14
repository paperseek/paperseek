# 部署与运维

PaperSeek 社区版将检索引擎、Vue 网页工作区、本地 SQLite 历史库、文献计量、引用图谱、CLI、HTTP API 和实验性综述编辑器打包在一起。你可以在个人电脑上用 `pip` 直接启动，也可以在服务器上用 Docker Compose 常驻部署。

只想在本机快速跑通第一次检索？请先看 [5 分钟本地快速开始](../get-started/local.md)。

## 方式一：安装 Python 包运行

需要 **Python 3.12 或更高版本**。官方 wheel 安装包已内置前端静态资源，无需安装 Node.js。*（注：Intel 芯片的老款 Mac 因上游缺少预编译 `cryptography` 包，直接 `pip` 安装需本机装有 Rust 工具链；使用下方的 Docker Compose 可跳过此依赖。）*

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

启动后访问 [http://127.0.0.1:8765](http://127.0.0.1:8765)，在左下角 **设置 → 模型 API** 中添加模型连接即可使用。

### 从 Git 源码仓库安装

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

若检出的开发分支尚未包含预构建的前端文件，请按[参与贡献指南](../developers/contributing.md)先执行前端构建。

## 方式二：Docker Compose 部署 {#docker-compose}

克隆仓库并基于根目录的 `compose.yaml` 启动容器：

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

- **端口与数据卷：** 默认仅向宿主机本机暴露 **`127.0.0.1:8765`**（可通过 `.env` 中的 `PAPERSEEK_PORT` 修改宿主机端口，容器内固定为 `8765`）；SQLite 数据库、产物文件、期刊分区表和加密密钥统一持久化在命名卷 `paperseek-data` 中。
- **预置环境配置：** 启动前可编辑 `.env` 填入默认模型与数据源密钥、代理池或网络监听配置。
- **容器内连接宿主机 Ollama：** 在设置中添加 Ollama 连接时，将接口地址填为 `http://host.docker.internal:11434/v1`（并确保宿主机 Ollama 已配置 `OLLAMA_HOST=0.0.0.0`）。

常用容器运维命令：

```sh
docker compose logs -f paperseek
docker compose stop
docker compose start
```

执行 `docker compose down` 只会移除容器，数据卷 `paperseek-data` 会安全保留；请勿附加 `--volumes`，除非你确定要清空所有历史和已保存密钥。

## 数据目录结构与环境变量加载

- **默认存储路径：** 直接用 Python 运行时，数据默认存放在 `~/.paperseek/` 目录下（包含 `paperseek.db`、`artifacts/`、`journal-metrics/` 以及用于加密已保存密钥的 `credentials.master.key`）。可通过 `--database /path/to/paperseek.db` 或环境变量 `PAPERSEEK_DATABASE` 指定其他路径。
- **整目录一并保管：** 数据库中保存的 API Key 依赖同目录下的 `credentials.master.key` 解密，迁移或备份时请将整个数据目录完整打包，切勿提交到 Git 仓库或放进公开网盘。
- **`.env` 与终端环境变量：** Docker Compose 会自动加载 `.env` 文件；而在宿主机终端直接运行 `paperseek serve` 或 `paperseek search` 时，程序读取的是当前进程环境变量（不会自动读取当前目录下的 `.env`）——你可以直接在网页 **设置** 中图形化保存连接，或通过 Shell / `systemd` 注入环境变量。

## 拆分运行 API 服务与后台 Worker

默认情况下，`paperseek serve` 会在单进程内同时启动 HTTP 服务与内嵌后台 Worker，日常个人或单机容器使用最为省心。如果需要通过 `systemd` / Supervisor 分别监管 Web 接口与任务执行器，只需让两者指向同一个 SQLite 数据库文件，并给 `serve` 加上 `--no-worker`：

```sh
paperseek serve --database /srv/paperseek/paperseek.db --no-worker
paperseek worker --database /srv/paperseek/paperseek.db
```

启用独立 `paperseek worker` 时请务必保留 `serve --no-worker`，避免同一进程额外多跑一个内嵌 Worker。

## 局域网访问与反向代理配置 {#network-access}

社区版按单人工作区设计，不带多用户账号登录系统，因此默认只监听本机回环地址 **`127.0.0.1`**。

如果你通过 `--host 0.0.0.0` 或 `.env` 中的 `PAPERSEEK_HOST=0.0.0.0` 将服务开放给局域网或服务器外部访问，所有能打开页面的访客都会共用同一套历史记录和已保存密钥——请务必配合 Tailscale / WireGuard 组网，或在反向代理层加上身份认证（如 Basic Auth / SSO）。

### 允许使用域名或计算机名访问（`PAPERSEEK_ALLOWED_HOSTS`）

由于没有登录页，为防止恶意网页通过 DNS 重绑定或跨站请求调用你本机的 PaperSeek，服务端默认启用两项安全校验：

1. **跨站写请求拦截：** 来自其他网站页面的浏览器修改请求会返回 **HTTP 403**（`cross_site_request`）。你自己的命令行或 Python/curl 脚本直调接口不受影响。
2. **访问主机名白名单：** 默认仅允许通过 `localhost` 和纯 IP 地址（如 `127.0.0.1`、`192.168.1.20`）访问。若通过自定义域名或局域网主机名访问，会返回 **HTTP 421**（`host_not_allowed`），将该域名加入 `PAPERSEEK_ALLOWED_HOSTS` 后重启即可放行：

::: code-group
```sh [macOS / Linux]
PAPERSEEK_ALLOWED_HOSTS=papers.example.org,my-pc.local paperseek serve --host 0.0.0.0
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_ALLOWED_HOSTS = "papers.example.org,my-pc.local"
paperseek serve --host 0.0.0.0
```
:::

Docker Compose 部署只需在 `.env` 中写入 `PAPERSEEK_ALLOWED_HOSTS=papers.example.org` 并重启容器。多个域名用英文逗号分隔；若外层已有网关鉴权，也可设为 `*` 放行任意主机名。

### 反向代理配置核对清单（Nginx / Caddy / Traefik）

- 让前端页面与 `/api/v1` 接口共用**完全一致的协议（HTTP/HTTPS）、域名和端口**。
- 将对外访问域名填入 `PAPERSEEK_ALLOWED_HOSTS`。
- 代理转发时保留原始 `Host` 请求头（若使用了非 80/443 端口，需一并保留端口号）。
- 若由反向代理终止 HTTPS（TLS），请转发 `X-Forwarded-Proto: https`，并通过 `FORWARDED_ALLOW_IPS` 让 Uvicorn 信任该代理服务器 IP。

## 备份与恢复

1. 备份前先停止 `paperseek serve`（以及独立 `paperseek worker` 或 Docker 容器），确保 SQLite 事务完整落盘。
2. 完整复制整个数据目录（`~/.paperseek/` 或 `paperseek-data` 卷内容），确保 `paperseek.db`、`artifacts/` 与 `credentials.master.key` 保持在同一目录结构下。
3. 恢复时建议先在临时路径启动并抽查历史记录、导出文件与密钥连接正常，再替换正式环境目录。

完整环境变量说明见[配置参考](../reference/configuration.md)，从旧版本升级的步骤见[升级至 1.0.0](upgrade.md)。
