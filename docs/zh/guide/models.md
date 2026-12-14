# 模型与排序

PaperSeek 的检索由两阶段配合完成：**主语言模型（LLM）**负责拆解问题、规划检索式、为最终候选文献打分并起草综述；而在把文献送入主模型精细打分前，**候选初排序**会先从几百上千篇召回文献中快速筛出最值得评估的一批。

## 1. 连接大模型（LLM）

在社区版（或在线版的**自带密钥**模式）中，打开左下角 **设置 → 模型 API → 添加连接**（在线版为 **设置 → 模型服务**）：

1. **类型**保持 **LLM**，选择**服务商**。系统已内置主流服务商预设，开箱即填：
   - **国内与区域服务商：** DeepSeek、阿里云百炼（DashScope）、硅基流动（SiliconFlow）、Moonshot（Kimi）、智谱（GLM）、火山引擎（豆包）、腾讯混元、百度千帆、魔搭（ModelScope）、中国科技云（CSTCloud）
   - **海外与聚合平台：** OpenAI、Anthropic、Google Gemini、OpenRouter、NVIDIA NIM
   - **本地部署与自定义接口：** **Ollama**（默认 `http://127.0.0.1:11434/v1`）与 **自定义（Custom）**
2. 从下拉框选择常用模型，或直接输入服务商支持的任意模型 ID，填入 **API 密钥**。
3. 可先点 **测试连接** 检查连通性（仅在内存中测试当前表单），确认通过后点 **保存**。
4. 在顶部的 **默认使用** 区域，为 **检索与评分** 和 **综述写作** 选定连接（例如检索打分用响应快的高性价比模型，写综述用长文本和推理更强的模型）。

*（在线版使用 **PaperSeek 服务** 模式时无需配 Key，直接从内置选项中选择即可。）*

### 接口类型（协议）与接口地址怎么填？

若选择 **自定义** 或展开 **高级** 调整地址，请确保**接口类型**与服务商文档一致：

| 接口类型 | 配置值 | 自动拼接的路径 | 常见接口地址（Base URL）写法 |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com`、`https://api.siliconflow.cn/v1`、`https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **接口地址填写提示：** 只需填写 API 根前缀（通常以 `/v1` 结尾，Anthropic 为域名根路径），**不要**把 `/chat/completions` 拼进接口地址框，也不要带 `?` 查询参数、`#` 片段或 `user:pass@` 账密。
- **修改已有连接时的密钥保留：** 编辑连接时，只要**服务商**和**接口地址**未改动，将密钥框留空即可沿用已保存的密钥；一旦更换了服务商或地址，系统会自动清空旧密钥，防止原密钥被误发往新地址。

## 2. 连接本地模型（Ollama / vLLM / LM Studio）

社区版非常适合对接本机或实验室局域网内的开源模型：

- **同一台电脑上的 Ollama：** 服务商直接选 **Ollama**（`http://127.0.0.1:11434/v1`，协议 `openai_chat`），模型框填入你已 `ollama pull` 的模型名（如 `qwen3:8b`），**API 密钥留空即可**。测试连接与正式检索一样享有 180 秒读取超时，首次冷启动加载权重也不会误报超时。
- **PaperSeek 跑在 Docker 中、Ollama 跑在宿主机：** 将地址中的 `127.0.0.1` 改为 `http://host.docker.internal:11434/v1`（若两者在同一 Docker Compose 网络中，也可用容器服务名如 `http://ollama:11434/v1`），并确认宿主机 Ollama 已允许非回环访问（`OLLAMA_HOST=0.0.0.0`）。
- **vLLM / LM Studio / SGLang：** 服务商选 **自定义**，接口类型选 `openai_chat`，接口地址填对应服务的 `/v1` 地址（如 `http://127.0.0.1:8000/v1`），按服务端要求选填密钥。

*（在线版 `paperseek.app` 运行在云端服务器，出于安全原因会拦截 `localhost`、`127.0.0.1` 和内网地址——连接本地模型请使用社区版。）*

## 3. 候选初排序 {#初排序方式}

一次检索经过多轮查询和引用扩展后，往往会抓回几百到几千篇去重候选文献。初排序的作用是先给整个候选池排个序，挑出最靠前的一批送给主语言模型逐篇精细评分：

| 初排序方式 | 工作原理 | 是否需要额外配置？ | 什么时候推荐用 |
| --- | --- | --- | --- |
| **本地融合** *（默认）* | 综合词项匹配（BM25）、本地哈希语义特征、被引/时效信号与多通道 RRF 融合 | **不需要** | 绝大多数日常场景直接用默认即可，零额外 API 配置与网络延迟 |
| **Embedding + Rerank** | 调用外部向量模型计算稠密语义相似度，可选再叠加重排模型（Reranker）精排 | 需添加 **Embedding** 连接 *（Reranker 可选）* | 跨语言/同义表达多，且手头已有硅基流动、百炼、OpenAI、NVIDIA 等向量/重排接口时 |
| **System One 决策** | 先做本地融合，再用高速决策小模型快速评估最多 2 倍预算的候选文献 | 需添加 **System One** 连接（如 TypeSafe `jev-latest` 或硅基流动 `SemIf`） | 跑 `深入` / `全面` 大预算检索时，在主模型打分前先高效筛掉偏题文献 |

### 配置 Jev（System One）或 Embedding + Rerank

1. 打开 **设置 → 模型 API → 添加连接**。
2. 将顶部的 **类型** 从 `LLM` 切换为 **System One**（内置 TypeSafe `jev-latest` 与硅基流动 `SemIf` 等预设），或切换为 **Embedding** / **Reranker** 添加对应接口。
3. 保存连接后，在 **默认使用 → 候选初排序**（或单次检索的 **更多选项 → 候选初排序**）中启用。

如果某次检索中外部 Embedding、Rerank 或 System One 接口临时超时报错，PaperSeek 会自动回退到本地融合顺序并在结果页顶部给出提示，保证整次检索不会白跑。遇到 401、404、429 等报错的排查方法见[故障排查与常见问题](../reference/troubleshooting.md)。
