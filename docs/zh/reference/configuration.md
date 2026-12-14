# 配置参考

PaperSeek 的配置按三个层级依次生效：

1. **服务端环境变量默认值**（进程环境变量 `PAPERSEEK_*`，或 Docker Compose 加载的 `.env`）；
2. **网页工作区全局设置**（**设置 → 模型 API / 数据源 / 通用** 中加密保存的连接与密钥）；
3. **单次任务参数**（新建检索页的 **更多选项** 或 CLI 命令行参数，提交后作为只读快照固化在该条历史记录中）。

## 社区版环境变量一览

Docker Compose 或服务器常驻部署可直接复制仓库根目录的 [.env.example](https://github.com/paperseek/paperseek/blob/main/.env.example) 修改使用。

| 环境变量名 | 默认值 / 可选值 | 用途说明 |
| --- | --- | --- |
| `PAPERSEEK_DATABASE` | `~/.paperseek/paperseek.db` | 本地 SQLite 数据库文件路径（同级目录同时存放 `artifacts/`、分区表缓存与加密主密钥 `credentials.master.key`） |
| `PAPERSEEK_HOST` | `127.0.0.1` *（Compose）* | `compose.yaml` 在宿主机绑定的监听地址（设为 `0.0.0.0` 可对外部设备开放） |
| `PAPERSEEK_PORT` | `8765` *（Compose）* | `compose.yaml` 映射到宿主机的端口号（容器内固定为 `8765`） |
| `PAPERSEEK_LLM_API_TYPE` | `openai_chat`、`openai_responses`、`anthropic_messages` | 默认主模型的接口协议类型 |
| `PAPERSEEK_LLM_BASE_URL` | 如 `https://api.deepseek.com` | 干净的 `http(s)://` API 根地址（不要拼接 `/chat/completions`，也不含查询参数或账密） |
| `PAPERSEEK_LLM_MODEL` | 如 `deepseek-chat` | 对应服务商支持的模型 ID |
| `PAPERSEEK_LLM_API_KEY` | *（本地无鉴权 Ollama 可留空）* | 默认主模型的 API 密钥 |
| `PAPERSEEK_OPENALEX_API_KEY` | *（可选，建议配置）* | OpenAlex 免费 API Key，支持填入多个 Key 轮询 |
| `PAPERSEEK_SEMANTIC_SCHOLAR_API_KEY` | *（可选）* | Semantic Scholar API Key |
| `PAPERSEEK_PUBMED_API_KEY` | *（可选）* | NCBI PubMed E-utilities API Key |
| `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` | *（查谷歌学术必填）* | Serper API Key，支持填入多个 Key 轮询 |
| `PAPERSEEK_WOS_API_KEY` | *（查 WoS 必填）* | Clarivate Web of Science Starter API Key |
| `PAPERSEEK_WOS_DB` | `WOS` | Web of Science 子库代码 |
| `PAPERSEEK_WANFANG_API_KEY` | *（查万方必填）* | 万方数据 AppKey |
| `PAPERSEEK_CONTACT_EMAIL` | *（可选）* | 发送给 OpenAlex / Crossref / PubMed 等礼貌访问池（Polite Pool）的联系邮箱 |
| `PAPERSEEK_UNPAYWALL_EMAIL` | *（可选）* | 启用检索后 Unpaywall 开放获取 PDF 自动查询所需的联系邮箱（网页设置页填写的邮箱优先；两者均为空则不查询） |
| `PAPERSEEK_PROXY_URLS` | *（可选）* | HTTP(S) 代理地址池（多个用逗号或换行分隔；设置后优先级高于网页设置页保存的代理） |
| `PAPERSEEK_PROXY_SCOPE` | `models,ip_limited_sources,other_sources` | 指定哪些出站请求走上述代理池 |
| `PAPERSEEK_MAX_CONCURRENT_RUNS` | `4` | 同时执行的检索与综述任务上限（设为 `0` 表示不限制） |
| `PAPERSEEK_ALLOWED_HOSTS` | *（默认放行 `localhost` 与 IP）* | 允许访问服务的域名或局域网主机名白名单，多个用英文逗号分隔，`*` 放行任意名称；见[局域网访问与反向代理](../self-hosting/index.md#network-access) |

*（`paperseek-mcp` HTTP 模式专用的 `PAPERSEEK_MCP_SERVICE_TOKEN` 等变量说明见 [MCP 指南](../developers/mcp.md#4-使用本地或私有-streamable-http（可选）)。）*

### 网页设置与终端环境变量的关系

- **只用网页端（`paperseek serve`）：** 无需在终端手动配环境变量——直接执行 `paperseek serve` 打开浏览器，在 **设置 → 模型 API** 和 **设置 → 数据源** 里图形化添加保存即可。
- **使用 Docker Compose：** `docker compose` 启动时会自动读取当前目录下的 `.env` 文件注入容器。
- **在终端跑 `paperseek search` 或使用 `paperseek-mcp`：** CLI 和 MCP 作为独立进程读取当前环境的变量（直接运行 Python 命令不会自动加载旁边文件夹里的 `.env`），请在终端或 MCP 客户端 `env` 中声明：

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

### OpenAlex 与 Serper 多 Key 轮询

`PAPERSEEK_OPENALEX_API_KEY` 和 `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY`（以及网页端对应输入框）均支持用逗号、分号或空白分隔填入多个**不同**的 API Key。请求时会自动轮换起始 Key，并将密钥失效（401/403）与临时限流（429）区分处理。

### 网络代理 {#网络代理}

当所在网络无法直连境外大模型、学术数据源或 GitHub 期刊分区表下载源，或者课题组/校园网公共出口 IP 被数据源限速时，可启用 HTTP(S) 代理：

- **网页端可视化配置：** 打开 **设置 → 通用 → 网络代理** 填入保存（在本机加密存储，界面仅显示主机与端口；执行 **清空已保存的密钥** 时会一并清除）。
- **通过环境变量配置：** 设置 `PAPERSEEK_PROXY_URLS` 与 `PAPERSEEK_PROXY_SCOPE`（环境变量优先级更高，此时网页设置页的代理栏会显示为只读；修改环境变量后需重启 `serve` / `worker`）：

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

| `PAPERSEEK_PROXY_SCOPE` 取值 | 走代理的流量范围 | 适用场景 |
| --- | --- | --- |
| `models` | LLM、Embedding、Reranker 与 System One 模型请求 *（`127.0.0.1` 与局域网模型地址始终直连）* | 所在网络无法直接连接海外模型接口（如 OpenAI、Anthropic、OpenRouter） |
| `ip_limited_sources` | arXiv、Crossref、PaperHub、OpenReview、国家哲社科、中华医学期刊库、从 GitHub 下载 ShowJCR / 北大核心 / CSSCI 分区表，以及**未填 Key** 时的 OpenAlex 和 PubMed | 无法直连 GitHub / arXiv，或校园网/办公室共享出口 IP 触发了数据源按 IP 限流 |
| `other_sources` | Semantic Scholar、Web of Science、Google Scholar（Serper）、万方数据，以及**已填 Key** 的 OpenAlex 和 PubMed | 这些接口按账号 Key 计费限流，仅在本地网络无法直连它们时才需勾选 |

- **运行细节：** 未勾选的范围沿用系统代理环境变量（`HTTPS_PROXY`、`NO_PROXY`）。填入多个代理地址时会按请求轮流切换，同时严格遵守各数据源的请求间隔与 `Retry-After` 冷却。配置代理后若代理本身不通会直接报错（如 HTTP `407` 代表代理账密鉴权失败，用户名密码含特殊字符时需做 URL 编码），不会静默退回直连。

### 并发任务 {#并发任务}

`PAPERSEEK_MAX_CONCURRENT_RUNS`（默认 `4`）控制最多同时执行多少个检索与综述任务，超出部分自动进入等待队列（设为 `0` 则不限制）。由于同一进程内所有并发任务共享各数据源的限速间隔和你的模型账户配额，保持在 `2～4` 往往比盲目调大能让单个任务更快跑完。

## 接口协议与初排序补充说明

- **协议与接口地址对应：** 绝大多数国产和第三方兼容接口使用 `openai_chat`，接口地址填到 `/v1` 即可（无需再拼 `/chat/completions`）；OpenAI 官方 Responses 接口用 `openai_responses`；Claude 原生接口用 `anthropic_messages`。详见[模型与排序](../guide/models.md)。
- **可选初排序连接：** 默认的**本地融合**无需配置额外服务；如需使用 **Embedding + Rerank** 或 **System One**（如 TypeSafe Jev、硅基流动 `SemIf`），在 **设置 → 模型 API** 中按对应类型添加连接即可。
- **在线版说明：** 在 `paperseek.app` 上，**PaperSeek 服务**模式由平台统一维护模型接口；**自带密钥**模式仅接受通过安全校验的公网接口地址，详见[在线服务概览](../online/index.md)。
