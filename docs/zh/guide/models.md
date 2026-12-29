# 模型与排序

PaperSeek 使用**语言模型（LLM）**执行检索式规划、相关性评分、引文核验辅助与综述撰写；在检索文献进入主模型评分前，通过**候选初排序**从大规模召回池中筛选进入最终评估的子集。

## 1. 配置模型与搜索连接

在社区版（或在线版**自带密钥**模式）中，进入左下角 **设置 → 模型服务**。页面下方通过 **5 个分类标签页**（`LLM`、`Embedding`、`Rerank`、`Decision`、`Search`）统一管理全部连接：

1. 点击 **添加连接**，在右侧抽屉顶部选择连接**类型**（如 `LLM` 或 `Search`），然后选择**服务商**。
2. **确认站点（适用于提供国内外双站点的服务商）**：
   - 选择 **月之暗面（Kimi）**、**阿里云百炼（千问）**、**智谱 AI（GLM）**、**硅基流动** 或 **火山方舟（豆包）** 时，表单会显示 **中国站 / 国际站** 切换开关，并在下方实时提示当前接口域名。
   - **默认站点规则**：新建连接时，中文界面默认选中 **中国站**，英文界面默认选中 **国际站**；**界面语言仅影响新建时的初始默认值**，后续切换界面语言不会改动任何已保存连接的地址。
   - **密钥独立保存**：同一服务商的中国站与国际站账号及 API 密钥彼此独立、不可混用。切换站点会自动同步更新接口地址（Base URL）与下方的 **获取中国站/国际站密钥** 控制台链接，用户可同时保存同一服务商的中国站与国际站连接（连接列表中会自动标注站点）。
3. 选择预设模型（支持的服务商可点击 **获取列表** 拉取可用模型）或直接输入模型 ID，填写 **API 密钥**。
4. 可点击 **测试连接** 在内存中验证当前草稿（测试操作不会自动写入数据库），确认连通后点击 **保存**。
5. 在页面顶部的 **默认使用** 卡片中，按 **文献检索**、**文献核验**、**综述写作** 三个功能标签页分别为不同任务指定默认模型或搜索服务。

*（在线版使用 **PaperSeek 服务** 模式时，模型与联网搜索路由由平台统一托管，无需填写个人密钥。）*

### 内置服务商与双站点端点速查

| 服务商 | 支持的连接类型 | 中国站接口地址（Base URL） | 国际站 / 单站点接口地址（Base URL） |
| --- | --- | --- | --- |
| **月之暗面（Kimi）** | `LLM` | `https://api.moonshot.cn/v1` | `https://api.moonshot.ai/v1` |
| **阿里云百炼（千问）** | `LLM`、`Embedding`、`Decision` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` |
| **阿里云百炼（千问）** | `Rerank` | `https://dashscope.aliyuncs.com/compatible-api/v1` | `https://dashscope-intl.aliyuncs.com/compatible-api/v1` |
| **智谱 AI（GLM / Z.ai）** | `LLM`、`Embedding` *（中国站另支持 `Search`）* | `https://open.bigmodel.cn/api/paas/v4` | `https://api.z.ai/api/paas/v4` |
| **硅基流动（SiliconFlow）** | `LLM`、`Embedding`、`Rerank` *（中国站另支持 `Decision`）* | `https://api.siliconflow.cn/v1` | `https://api.siliconflow.com/v1` |
| **火山方舟（豆包 / BytePlus）** | `LLM` | `https://ark.cn-beijing.volces.com/api/v3` | `https://ark.ap-southeast.bytepluses.com/api/v3` |
| **DeepSeek** | `LLM`、`Search` | — | `https://api.deepseek.com` |
| **OpenAI** | `LLM`、`Embedding`、`Decision`、`Search` | — | `https://api.openai.com/v1` |
| **Anthropic（Claude）** | `LLM` | — | `https://api.anthropic.com` |
| **Google Gemini** | `LLM`、`Decision` | — | `https://generativelanguage.googleapis.com/v1beta/openai` *（LLM）* |
| **OpenRouter** | `LLM`、`Embedding`、`Rerank`、`Decision` | — | `https://openrouter.ai/api/v1` |
| **NVIDIA NIM** | `LLM`、`Embedding`、`Rerank`、`Decision` | — | `https://integrate.api.nvidia.com/v1` *（Rerank 走专用检索端点）* |
| **腾讯混元 / 百度千帆 / 魔搭社区** | `LLM` *（魔搭另支持 `Embedding`）* | `tokenhub.tencentmaas.com/v1` / `qianfan.baidubce.com/v2` / `api-inference.modelscope.cn/v1` | — |
| **Cohere / Voyage AI / Jina AI** | `Embedding`、`Rerank` | — | `api.cohere.com/v2` / `api.voyageai.com/v1` / `api.jina.ai/v1` |
| **Tavily（推荐）/ Brave / Exa / Serper / SearXNG** | `Search` | — | 各搜索服务商官方接口（SearXNG 填写自建实例地址，免密钥） |
| **Ollama** | `LLM`、`Embedding`、`Decision` | — | `http://127.0.0.1:11434/v1`（本机或局域网服务，默认免密钥） |

### 同站点跨类型密钥复用

当你在同一服务商、**同一站点**下配置多个类型的官方连接时（例如先添加了阿里云百炼国际站的 `LLM` 连接，随后再添加阿里云百炼国际站的 `Embedding` 或 `Rerank` 连接；或用 DeepSeek 官方 `LLM` 连接派生 `Search` 连接）：

- 表单中会自动出现 **密钥来源** 选项，可直接选择 **沿用** 已有同站点连接的密钥。
- 沿用连接仅存储密钥引用，后续更新源连接密钥时会自动同步生效；删除源连接前，需先解除或更换引用它的连接。
- 为防止跨区域串用导致 `401` 鉴权失败，**中国站与国际站之间、以及自定义（Custom）反代地址均不允许跨端点复用密钥**。

### 接口协议与自定义地址格式

配置 **自定义（Custom）** 连接或展开 **高级** 核对参数时，请确保**接口类型**与服务商协议一致：

| 接口类型 | 配置值 | 自动拼接路径 | 接口地址（Base URL）示例 |
| --- | --- | --- | --- |
| **OpenAI Chat Completions** | `openai_chat` | `/chat/completions` | `https://api.deepseek.com`、`https://api.siliconflow.cn/v1`、`https://openrouter.ai/api/v1` |
| **OpenAI Responses** | `openai_responses` | `/responses` | `https://api.openai.com/v1` |
| **Anthropic Messages** | `anthropic_messages` | `/v1/messages` | `https://api.anthropic.com` |

- **接口地址格式要求**：填写 API 根路径（通常以 `/v1` 结尾，Anthropic 为域名根地址），**切勿附加** `/chat/completions`、`/responses` 或 `/v1/messages`。接口地址中不得包含查询参数（`?...`）、片段（`#...`）或 `user:pass@` 认证字段。
- **编辑已有连接时的密钥保护**：修改已有连接时，仅在**服务商与接口地址均未改变**的前提下，留空密钥框才会保留原密钥；切换站点、更改服务商或修改接口地址均会要求重新填写对应端点的密钥。

## 2. 连接本地模型服务（Ollama / vLLM / LM Studio）

社区版支持接入本机或局域网内部署的模型推理服务：

- **本机直连 Ollama**：服务商选择 **Ollama**（`http://127.0.0.1:11434/v1`，协议 `openai_chat`），模型框填写本地已拉取的模型标签（如 `qwen3:8b`），未启用鉴权时 **API 密钥**留空。连接测试采用 10 秒连接超时与 180 秒读取超时，兼容首次冷启动加载模型权重。
- **Docker Compose 容器连接宿主机 Ollama**：将接口地址改为 `http://host.docker.internal:11434/v1`（同处一个 Docker 网络时也可使用容器服务名如 `http://ollama:11434/v1`），并确认宿主机 Ollama 已监听非回环网卡（`OLLAMA_HOST=0.0.0.0`）。
- **vLLM / LM Studio / SGLang**：服务商选择 **自定义**，接口类型设为 `openai_chat`，接口地址填写对应服务的 `/v1` 端点（如 `http://127.0.0.1:8000/v1`），按服务端鉴权设置填写密钥。

::: info 在线版公网端点策略
在线版 `paperseek.app` 的**自带密钥**模式由云端服务器发起请求，出于 SSRF 安全防护策略，会拒绝 `localhost`、`127.0.0.1` 及私有局域网地址。连接本机或内网模型服务请部署社区版。
:::

## 3. 候选初排序 {#初排序方式}

多路检索与引用扩展通常会获取数百至数千篇去重候选文献。初排序用于对完整候选池排序，并选取靠前的子集提交至主语言模型进行相关性精评：

| 初排序方式 | 实现机制 | 额外连接要求 | 适用场景 |
| --- | --- | --- | --- |
| **本地融合** *（默认）* | 综合词项匹配（BM25）、本地哈希语义特征、被引/时效信号与多路 RRF 融合 | **无需额外连接** | 默认推荐方案，零外部排序开销、响应最快 |
| **Embedding + Rerank** | 调用外部向量模型计算稠密语义相似度，可选叠加重排序（Rerank）模型精排 | 需配置 **Embedding** 连接 *（Rerank 可选）* | 需要稠密向量语义召回，且已配置硅基流动、阿里云百炼、OpenAI、NVIDIA、Jina、Voyage 或 Cohere 等向量/重排接口时 |
| **Decision** | 先执行本地融合，再使用快速决策模型评估最多 2 倍预算的候选集 | 需配置 **Decision** 连接（如 OpenRouter / TypeSafe `jev-1.16` 或硅基流动 `SemIf`） | 执行 `深入` / `全面` 预算检索时，在主模型评分前先行快速筛除低相关候选 |

### 配置 Decision 或 Embedding + Rerank

1. 打开 **设置 → 模型服务**，在下方连接分段栏切换至 **Embedding**、**Rerank** 或 **Decision**，点击 **添加连接** 并保存。
2. 在页面顶部的 **默认使用 → 文献检索 → 候选初排序**（或单次检索页的 **更多选项 → 候选初排序**）中选择对应模式并绑定连接。

执行过程中若可选的 Embedding、Rerank 或 Decision 请求异常，系统会自动降级保留本地融合排序并在结果页顶部提示警告，确保检索任务正常完成。HTTP `401`、`404`、`429` 等错误排查参见[故障排查](../reference/troubleshooting.md)。
