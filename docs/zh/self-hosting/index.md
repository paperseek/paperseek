# 部署与运维

PaperSeek 社区版将检索引擎、Vue 前端工作区、本地 SQLite 数据库、文献计量、引用图谱、CLI、HTTP API 及实验性综述编辑器集成于单一发行包中。支持通过 Python `pip` 直接运行，或使用 Docker Compose 容器化部署。

> 如需在个人计算机上快速完成首次安装与检索，请参见[本地快速开始](../get-started/local.md)。

## 方式一：通过 Python 包部署

环境要求：**Python 3.12 或更高版本**。官方 wheel 安装包已内置前端静态资源，无需安装 Node.js。*（说明：采用 Intel 芯片的旧款 macOS 设备因上游缺少预编译 `cryptography` 二进制包，直接执行 `pip install` 需具备 Rust 编译工具链；改用 Docker Compose 部署可免去该依赖。）*

```sh
python -m pip install "paperseek==1.2.0rc1"
paperseek serve
```

启动后访问 [http://127.0.0.1:8765](http://127.0.0.1:8765)，在 **设置 → 模型服务** 中配置模型连接即可使用。

### 从 Git 源码安装

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

若检出的开发分支未包含预构建的前端静态文件，请按[贡献指南](../developers/contributing.md)先完成 `web/` 前端构建。

## 方式二：通过 Docker Compose 部署 {#docker-compose}

克隆仓库并使用根目录下的 `compose.yaml` 启动服务：

::: code-group
```sh [macOS / Linux]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.2.0-rc1 docker compose up -d
```
```powershell [Windows PowerShell]
git clone https://github.com/paperseek/paperseek.git
cd paperseek
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.2.0-rc1"
docker compose up -d
```
:::

- **端口映射与数据卷**：默认仅向宿主机本机映射 **`127.0.0.1:8765`**（可通过 `.env` 中的 `PAPERSEEK_PORT` 修改宿主机端口，容器内部固定监听 `8765`）；SQLite 数据库、产物文件、期刊分区表与加密密钥持久化存储在命名卷 `paperseek-data` 中。
- **预置环境变量**：启动前可编辑 `.env` 配置默认模型与数据源密钥、代理池或网络监听地址。
- **容器连接宿主机 Ollama**：添加 Ollama 连接时，将接口地址配置为 `http://host.docker.internal:11434/v1`（并确认宿主机 Ollama 已配置 `OLLAMA_HOST=0.0.0.0`）。

常用容器管理命令：

```sh
docker compose logs -f paperseek
docker compose stop
docker compose start
```

执行 `docker compose down` 会移除容器并保留 `paperseek-data` 命名卷；附加 `--volumes` 参数则会同时删除数据卷及其中保存的所有数据。

## 数据目录与环境变量加载

- **默认存储路径**：直接通过 Python 运行时，数据默认存储在 `~/.paperseek/` 目录下（包含 `paperseek.db`、`artifacts/`、`journal-metrics/` 及凭据加密主密钥 `credentials.master.key`）。可通过 `--database /path/to/paperseek.db` 或环境变量 `PAPERSEEK_DATABASE` 指定自定义路径。
- **目录完整性要求**：数据库中加密保存的密钥依赖同级目录下的 `credentials.master.key` 解密，备份或迁移时必须将整个数据目录完整保存，切勿提交至版本库或置于公开共享目录。
- **环境变量加载方式**：Docker Compose 启动时会自动加载 `.env` 文件；在宿主机直接执行 `paperseek serve` 或 `paperseek search` 时，程序读取当前进程环境变量，不会自动读取工作目录下的 `.env` 文件——可通过 Shell / `systemd` 注入环境变量，或直接在 Web 界面 **设置** 中配置连接。

## 分离部署 API 服务与后台 Worker

默认情况下，`paperseek serve` 会在同一进程内启动 HTTP 服务与内嵌 Worker。如需使用 `systemd` 或 Supervisor 分别管理 Web 进程与任务执行进程，可为 `serve` 指定 `--no-worker`，并让独立的 `paperseek worker` 进程指向同一 SQLite 数据库文件：

```sh
paperseek serve --database /srv/paperseek/paperseek.db --no-worker
paperseek worker --database /srv/paperseek/paperseek.db
```

启动独立 `paperseek worker` 时请确保 `serve` 带有 `--no-worker` 参数，避免重复启动内嵌 Worker。

## 网络访问与反向代理 {#network-access}

社区版按单用户可信环境设计，无内置多用户登录鉴权，默认仅监听回环地址 **`127.0.0.1`**。

若通过 CLI 参数 `--host 0.0.0.0` 或 `.env` 中的 `PAPERSEEK_HOST=0.0.0.0` 向局域网或外部网络开放服务，所有可访问该地址的用户将共享同一套设置、已保存密钥与历史记录。对外开放前请务必通过 VPN（如 Tailscale / WireGuard）或反向代理认证（如 Basic Auth / SSO）限制访问权限。

### 配置允许访问的主机名（`PAPERSEEK_ALLOWED_HOSTS`）

为防范无登录场景下的跨站请求伪造与 DNS 重绑定攻击，服务端默认执行两项请求校验：

1. **跨站写请求校验**：来自其他站点页面的浏览器修改请求会被拒绝并返回 **HTTP 403**（`cross_site_request`）。非浏览器端发起的脚本或 API 调用不受影响。
2. **Host 请求头白名单**：默认仅接受 `localhost` 及 IP 地址（如 `127.0.0.1`、`192.168.1.20`）。使用自定义域名或局域网主机名访问时会返回 **HTTP 421**（`host_not_allowed`），需将该主机名写入 `PAPERSEEK_ALLOWED_HOSTS` 后重启服务：

::: code-group
```sh [macOS / Linux]
PAPERSEEK_ALLOWED_HOSTS=papers.example.org,my-pc.local paperseek serve --host 0.0.0.0
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_ALLOWED_HOSTS = "papers.example.org,my-pc.local"
paperseek serve --host 0.0.0.0
```
:::

Docker Compose 部署可在 `.env` 中配置 `PAPERSEEK_ALLOWED_HOSTS=papers.example.org` 并重启容器。多个主机名以英文逗号分隔；若外层网关已配置访问控制，可设为 `*` 接受任意主机名。

### 反向代理配置要求（Nginx / Caddy / Traefik）

- Web 工作区与 `/api/v1` 接口需通过**相同的协议（HTTP/HTTPS）、主机名与端口**对外提供服务。
- 将对外域名加入 `PAPERSEEK_ALLOWED_HOSTS`。
- 代理转发时保留原始 `Host` 请求头（包含非默认端口）。
- 若由反向代理终止 TLS（HTTPS），需转发原始协议头（如 `X-Forwarded-Proto: https`），并通过 `FORWARDED_ALLOW_IPS` 配置 Uvicorn 信任该代理服务器地址。

## 检索参考附件的可选系统组件 {#attachment-tools}

PaperSeek 安装包已内置 `LiteParse`（原生 `PDFium` 与 `Tesseract` 绑定）以及纯 Python `.docx` / `.xlsx` 解析器，带文字层的 PDF、Word `.docx`、Excel `.xlsx` 与各类纯文本 / 题录附件无需安装额外系统软件即可直接解析。社区版自部署可按需配置以下两个可选组件（均仅在上传对应文件时按需单次调用，平时不驻留后台也不占用空闲内存）：

- **`LibreOffice`（`soffice`）**：用于将 `.pptx`、`.ppt`、`.doc`、`.xls`、`.odt`、`.odp`、`.ods` 与 `.rtf` 等 Office 文档转换为 PDF 后提取版面文本（例如 Debian / Ubuntu 可执行 `apt-get install --no-install-recommends libreoffice-writer-nogui libreoffice-impress-nogui libreoffice-calc-nogui`，macOS 可执行 `brew install --cask libreoffice`，Windows 安装标准版 LibreOffice 即可自动识别）。若安装在自定义路径，可通过环境变量 `PAPERSEEK_LIBREOFFICE_PATH` 指定可执行文件或目录。
- **Tesseract 语言数据包（`tessdata`）**：用于对无文字层的扫描版 PDF 与上传图片执行本地 OCR 识别（例如 Debian / Ubuntu 可执行 `apt-get install --no-install-recommends tesseract-ocr-eng tesseract-ocr-chi-sim`）。自定义语言包目录可通过 `PAPERSEEK_TESSDATA_PATH` 指定。

## 数据备份与恢复

1. 备份前先停止 `paperseek serve`（以及独立 `paperseek worker` 或 Docker 容器），确保 SQLite 未完成写入全部提交至磁盘。
2. 完整复制整个数据目录（`~/.paperseek/` 或 `paperseek-data` 数据卷），确保 `paperseek.db`、`artifacts/` 与 `credentials.master.key` 保持在同一目录层级。
3. 恢复数据时，建议先在独立临时路径启动服务，验证历史记录、导出文件与密钥连接正常后，再替换正式环境目录。

完整环境变量说明参见[配置参考](../reference/configuration.md)，旧版本升级步骤参见[升级至 1.2.0-rc1](upgrade.md)。
