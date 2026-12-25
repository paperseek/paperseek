# 模型与排序

PaperSeek 使用**主语言模型（LLM）**执行检索式规划、相关性评分与综述撰写；在文献进入主模型评分前，通过**候选初排序**从大规模召回池中筛选进入最终评估的子集。

## 1. 配置语言模型连接

在社区版（或在线版**自带密钥**模式）中，进入左下角 **设置 → 模型 API → 添加连接**（在线版为 **设置 → 模型服务**）：

1. **类型**保持 **LLM**，选择**服务商**。系统内置以下服务商预设：
   - **国内与区域平台**：DeepSeek、阿里云百炼（DashScope）、硅基流动（SiliconFlow）、Moonshot、智谱（GLM）、火山引擎（豆包）、腾讯混元、百度千帆、魔搭（ModelScope）
   - **海外与聚合平台**：OpenAI、Anthropic、Google Gemini、OpenRouter、NVIDIA NIM
   - **本地与自定义服务**：**Ollama**（默认 `http://127.0.0.1:11434/v1`）与 **自定义（Custom）**
2. 选择预设模型或直接输入服务商支持的模型 ID，填写 **API 密钥**。
3. 可点击 **测试连接** 验证当前表单草稿（测试操作不会自动保存连接），确认正常后点击 **保存**。
4. 在顶部的 **默认使用** 区域，分别为 **检索与评分** 和 **综述写作** 指定默认连接（检索评分与综述写作可配置不同的模型）。

*（在线版使用 **PaperSeek 服务** 模式时，模型端点与密钥由平台统一托管。）*

### 新建配置与密钥复用

| 类型 | 首选服务商 | 预填模型或参数 |
| --- | --- | --- |
| LLM | OpenAI | `gpt-6-luna` |
| Embedding | OpenAI | `text-embedding-3-small` |
| Rerank | 硅基流动 | `BAAI/bge-reranker-v2-m3` |
| Decision | OpenRouter | `typesafe/jev-1.16` |
| Search | Tavily | `search_depth=basic` |

以上是新增连接时的预填值。现有连接及 PaperSeek 服务的默认模型保持原样。部分服务商支持点击**获取列表**，也可手动输入模型 ID。

使用同一服务商的官方地址时，可在**密钥来源**中沿用已有连接。新连接只保存引用，源密钥更新后自动生效。删除源连接前，先为引用它的连接更换密钥。自定义地址需要单独配置密钥。

Ollama 可以在本机提供 LLM、Embedding 和 Decision。自定义 Decision 使用 System One 兼容接口。在线版只能访问公网服务。

### 接口协议与基础地址

配置 **自定义** 连接或展开 **高级** 选项时，需确保**接口类型**与服务商接口规范一致：

| 接口类型 | 配置值 | 自动拼接路径 | 接口地址（Base URL）示例 |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com`、`https://api.siliconflow.cn/v1`、`https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **接口地址格式要求**：填写 API 根路径（通常以 `/v1` 结尾，Anthropic 为域名根地址），无需附加 `/chat/completions`、`/responses` 或 `/v1/messages`。接口地址中不得包含查询参数（`?...`）、片段标识符（`#...`）或 `user:pass@` 认证信息。
- **编辑已有连接时的密钥保留**：修改已有连接时，仅在**服务商**与**接口地址**均未变更的前提下，留空密钥框才会保留已存储的密钥；更改服务商或接口地址会自动清除原密钥，确保密钥不会发送至其他端点。

## 2. 连接本地模型服务（Ollama / vLLM / LM Studio）

社区版支持接入本机或局域网内部署的模型推理服务：

- **本机直连 Ollama**：服务商选择 **Ollama**（`http://127.0.0.1:11434/v1`，协议 `openai_chat`），模型框填写本地已下载的模型标签（如 `qwen3:8b`），未启用鉴权时 **API 密钥**留空。Ollama 连接测试采用与正式检索一致的超时参数（连接超时 10 秒、响应读取超时 180 秒），兼容首次冷启动加载模型。
- **Docker Compose 容器连接宿主机 Ollama**：将接口地址改为 `http://host.docker.internal:11434/v1`（若同处一个 Docker 网络也可使用容器服务名如 `http://ollama:11434/v1`），并确认宿主机 Ollama 已允许非回环地址访问（`OLLAMA_HOST=0.0.0.0`）。
- **vLLM / LM Studio / SGLang**：服务商选择 **自定义**，接口类型设为 `openai_chat`，接口地址填写对应服务的 `/v1` 端点（如 `http://127.0.0.1:8000/v1`），按服务端鉴权要求填写密钥。

::: info 在线版端点限制
在线版 `paperseek.app` 的**自带密钥**模式由云端服务器发起请求，出于 SSRF 安全防护策略，会拒绝 `localhost`、`127.0.0.1` 及私有局域网地址。连接本地或内网模型服务请使用社区版。
:::

## 3. 候选初排序 {#初排序方式}

多路检索与引用扩展通常会获取数百至数千篇去重候选文献。初排序用于对完整候选池排序，并选取靠前的子集提交至主语言模型进行相关性评分：

| 初排序方式 | 实现机制 | 额外连接要求 | 适用场景 |
| --- | --- | --- | --- |
| **本地融合** *（默认）* | 综合词项匹配（BM25）、本地哈希语义特征、被引/时效信号与多路 RRF 融合 | **无需额外连接** | 默认推荐方案，无需配置外部排序接口，无额外网络开销 |
| **Embedding + Rerank** | 调用外部向量模型计算稠密语义相似度，可选叠加重排序（Reranker）模型精排 | 需配置 **Embedding** 连接 *（Reranker 可选）* | 需要稠密向量语义召回，且已具备硅基流动、阿里云百炼、OpenAI、NVIDIA 等向量/重排接口时 |
| **Decision** | 先执行本地融合，再使用快速决策模型评估最多 2 倍预算的候选集 | 需配置 **Decision** 连接（如 TypeSafe `jev-1.16.0` 或硅基流动 `SemIf`） | 执行 `深入` / `全面` 预算检索时，在主模型评分前先行筛除低相关候选 |

### 配置 Decision（Jev）或 Embedding + Rerank

1. 打开 **设置 → 模型 API → 添加连接**。
2. 将 **类型** 切换为 **Decision**（内置 TypeSafe `jev-1.16.0` 与硅基流动 `SemIf` 预设），或切换为 **Embedding** / **Reranker** 添加对应连接。
3. 保存连接后，在 **默认使用 → 候选初排序**（或单次检索的 **更多选项 → 候选初排序**）中选择对应模式。

执行过程中若可选的 Embedding、Rerank 或 Decision 服务请求失败，系统会自动回退为本地融合排序并在结果页顶部显示警告提示，不影响任务完成。HTTP 401、404、429 等错误排查参见[故障排查](../reference/troubleshooting.md)。
