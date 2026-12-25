# 配置参考

PaperSeek 的配置按以下三个层级依次生效：

1. **服务端部署默认值**（进程环境变量 `PAPERSEEK_*`，或 Docker Compose 加载的 `.env` 文件）；
2. **工作区全局设置**（Web 界面 **设置 → 通用设置 / 模型服务 / 数据源设置** 中加密保存的连接与密钥）；
3. **单次任务参数**（检索表单 **更多选项** 或 CLI 命令行参数，提交后作为只读快照保存在对应历史记录中）。

## 社区版环境变量

Docker Compose 或服务器部署可复制仓库根目录的 [.env.example](https://github.com/paperseek/paperseek/blob/main/.env.example) 作为初始模板。

| 环境变量 | 默认值 / 可选值 | 说明 |
| --- | --- | --- |
| `PAPERSEEK_DATABASE` | `~/.paperseek/paperseek.db` | 本地 SQLite 数据库路径（同级目录存放 `artifacts/`、`journal-metrics/` 与凭据加密主密钥 `credentials.master.key`） |
| `PAPERSEEK_HOST` | `127.0.0.1` *（Compose）* | `compose.yaml` 在宿主机绑定的监听地址（设为 `0.0.0.0` 可对外部设备开放） |
| `PAPERSEEK_PORT` | `8765` *（Compose）* | `compose.yaml` 映射至宿主机的端口（容器内部固定为 `8765`） |
| `PAPERSEEK_LLM_API_TYPE` | `openai_chat`、`openai_responses`、`anthropic_messages` | 默认主模型的接口协议类型 |
| `PAPERSEEK_LLM_BASE_URL` | 如 `https://api.deepseek.com` | 标准 `http(s)://` API 根地址（不附加 `/chat/completions`，且不含查询参数或认证信息） |
| `PAPERSEEK_LLM_MODEL` | 如 `deepseek-chat` | 对应服务商支持的模型 ID |
| `PAPERSEEK_LLM_API_KEY` | *（本地无鉴权 Ollama 留空）* | 默认主模型的 API 密钥 |
| `PAPERSEEK_OPENALEX_API_KEY` | *（可选，建议配置）* | OpenAlex API Key，支持配置多个密钥轮询 |
| `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY` | *（可选）* | Semantic Scholar API Key |
| `PAPERSEEK_PUBMED_API_KEY` | *（可选）* | NCBI PubMed E-utilities API Key |
| `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` | *（检索 Scholar 必填）* | Serper API Key，支持配置多个密钥轮询 |
| `PAPERSEEK_WOS_API_KEY` | *（检索 WoS 必填）* | Clarivate Web of Science Starter API Key |
| `PAPERSEEK_WOS_DB` | `WOS` | Web of Science 数据库代码 |
| `PAPERSEEK_WANFANG_API_KEY` | *（检索万方必填）* | 万方数据 AppKey |
| `PAPERSEEK_CONTACT_EMAIL` | *（可选）* | 发送至支持礼貌访问池（Polite Pool）数据源（如 OpenAlex / Crossref / DataCite / PubMed）的联系邮箱 |
| `PAPERSEEK_UNPAYWALL_EMAIL` | *（可选）* | 启用 Unpaywall 开放获取 PDF 查询所需的联系邮箱（Web 设置页保存的邮箱优先；均未填写则关闭查询） |
| `PAPERSEEK_PROXY_URLS` | *（可选）* | HTTP(S) 代理地址池（以逗号或换行分隔；优先级高于 Web 设置页保存的代理） |
| `PAPERSEEK_PROXY_SCOPE` | `models,ip_limited_sources,other_sources` | 指定通过 `PAPERSEEK_PROXY_URLS` 转发的请求范围 |
| `PAPERSEEK_MAX_CONCURRENT_RUNS` | `4` | 同时执行的检索与综述任务数上限（设为 `0` 表示不限制） |
| `PAPERSEEK_ALLOWED_HOSTS` | *（默认允许 `localhost` 与 IP）* | 允许访问服务的域名或局域网主机名列表，多个以英文逗号分隔，`*` 允许任意主机名；参见[网络访问与反向代理](../self-hosting/index.md#network-access) |
| `PAPERSEEK_LIBREOFFICE_PATH` | *（自动探测）* | 可选，指定本机 `soffice` / `libreoffice` 可执行文件或所在目录，用于转换 `.doc`、`.pptx`、ODF/RTF 等检索参考附件 |
| `PAPERSEEK_TESSDATA_PATH` | *（自动探测）* | 可选，指定包含 Tesseract `.traineddata`（如 `eng`、`chi_sim`）的 `tessdata` 目录，用于扫描版 PDF 与图片附件 OCR |

*（`paperseek-mcp` HTTP 模式使用的 `PAPERSEEK_MCP_SERVICE_TOKEN` 等变量参见 [MCP 指南](../developers/mcp.md#streamable-http)。）*

### Web 界面设置与进程环境变量

- **使用 Web 界面（`paperseek serve`）**：无需预先在终端设置 `PAPERSEEK_LLM_*`，启动 `paperseek serve` 后可直接在 **设置 → 模型服务** 与 **设置 → 数据源设置** 中配置并保存连接。
- **使用 Docker Compose**：`docker compose` 会自动读取 `.env` 文件并将变量传入容器。
- **使用命令行（`paperseek search`）或 `paperseek-mcp`**：CLI 与 MCP 作为独立进程读取当前进程环境变量（直接执行 Python 命令不会自动加载工作目录下的 `.env` 文件），请在 Shell 或 MCP 客户端配置 `env` 中声明：

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_LLM_API_TYPE="openai_chat"
export PAPERSEEK_LLM_BASE_URL="https://api.deepseek.com"
export PAPERSEEK_LLM_MODEL="deepseek-chat"
export PAPERSEEK_LLM_API_KEY="<你的模型密钥>"
paperseek serve
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_LLM_API_TYPE = "openai_chat"
$env:PAPERSEEK_LLM_BASE_URL = "https://api.deepseek.com"
$env:PAPERSEEK_LLM_MODEL = "deepseek-chat"
$env:PAPERSEEK_LLM_API_KEY = "<你的模型密钥>"
paperseek serve
```
:::

### OpenAlex 与 Serper 多密钥轮询

`PAPERSEEK_OPENALEX_API_KEY` 与 `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY`（以及 Web 界面对应密钥框）支持填写以逗号、分号或空白分隔的多个不同 API Key。系统在请求时自动轮换起始密钥，并将鉴权错误（HTTP 401/403）与临时限流（HTTP 429）分别处理。

### 网络代理 {#网络代理}

当本地网络无法直连外部模型服务、学术数据源或 GitHub 期刊分区表下载源，或共享出口 IP 触发数据源限流时，可配置 HTTP(S) 代理：

- **Web 界面配置**：进入 **设置 → 通用设置 → 网络代理** 保存代理地址（在本地加密存储，保存后仅显示主机与端口；执行 **清空已保存的密钥** 时一并清除）。
- **环境变量配置**：设置 `PAPERSEEK_PROXY_URLS` 与 `PAPERSEEK_PROXY_SCOPE`（环境变量优先级更高，设置后 Web 界面代理栏显示为只读；修改环境变量后需重启 `serve` 与 `worker`）：

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_PROXY_URLS="http://127.0.0.1:7890"
export PAPERSEEK_PROXY_SCOPE="models,ip_limited_sources"
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_PROXY_URLS = "http://127.0.0.1:7890"
$env:PAPERSEEK_PROXY_SCOPE = "models,ip_limited_sources"
```
:::

| `PAPERSEEK_PROXY_SCOPE` 取值 | 代理转发流量范围 | 适用场景 |
| --- | --- | --- |
| `models` | LLM、Embedding、Reranker 与 Decision 请求 *（`127.0.0.1` 与局域网地址始终直连）* | 本地网络无法直接连接外部模型服务接口 |
| `ip_limited_sources` | arXiv、Crossref、DataCite、PaperHub、OpenReview、国家哲社科、中华医学期刊库、GitHub 分区表下载（ShowJCR 与北大核心 / CSSCI），以及未配置密钥时的 OpenAlex 和 PubMed | 无法直连 GitHub / arXiv，或共享出口 IP 触发了数据源按网络地址限流 |
| `other_sources` | Semantic Scholar、Web of Science、Google Scholar（Serper）、万方数据，以及已配置密钥的 OpenAlex 和 PubMed | 此类接口按密钥计量配额，仅在网络无法直连对应接口时需要启用 |

- **转发行为说明**：未勾选的流量范围沿用系统代理环境变量（`HTTPS_PROXY`、`NO_PROXY`）。配置多个代理地址时按请求轮换使用，同时维持各数据源的请求间隔与 `Retry-After` 冷却控制。已配置的代理连接失败时直接返回错误（HTTP `407` 表示代理认证失败，用户名与密码中的特殊字符需进行 URL 编码），不会自动回退至直连。

### 并发任务 {#并发任务}

`PAPERSEEK_MAX_CONCURRENT_RUNS`（默认值 `4`）设定同时执行的检索与综述任务数量上限，超出上限的任务进入等待队列（设为 `0` 表示取消上限）。由于同一进程内的并发任务共享数据源限速间隔与模型服务商配额，将该值维持在 `2–4` 通常比继续调高更有利于缩短单个任务的完成时间。

## 接口协议与可选排序补充

- **协议与基础地址匹配**：大多数 OpenAI 兼容服务使用 `openai_chat`，基础地址通常以 `/v1` 结尾（无需拼接 `/chat/completions`）；OpenAI 官方 Responses 接口使用 `openai_responses`；Claude 原生接口使用 `anthropic_messages`。详见[模型与排序](../guide/models.md)。
- **初排序连接配置**：默认的**本地融合**无需配置外部接口；启用 **Embedding + Rerank** 或 **Decision**（如 TypeSafe Jev、硅基流动 `SemIf`）时，需在 **设置 → 模型服务** 中添加对应类型的连接。
- **在线版说明**：在 `paperseek.app` 上，**PaperSeek 服务**由平台管理模型连接，**自带密钥**模式仅允许保存通过安全校验的公网接口地址，详见[在线服务概览](../online/index.md)。
