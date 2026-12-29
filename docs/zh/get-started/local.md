# 本地快速开始

在本地计算机上安装 PaperSeek 社区版，配置模型连接并完成首次文献检索。

> 如需免安装直接在浏览器中使用，请参见[在线快速开始](online.md)。如需使用容器部署，请参见 [Docker Compose 部署](../self-hosting/index.md#docker-compose)。

## 1. 安装 PaperSeek

环境要求：**Python 3.12 或更高版本**。建议在独立虚拟环境中安装：

::: code-group
~~~bash [macOS / Linux]
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "paperseek==1.2.0rc2"
~~~
~~~powershell [Windows PowerShell]
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "paperseek==1.2.0rc2"
~~~
:::

安装包已内置构建完成的前端静态资源，运行无需安装 Node.js（仅在修改前端源码重新打包时需要 Node.js，详见[贡献指南](../developers/contributing.md)）。

## 2. 启动本地服务

~~~bash
paperseek serve
~~~

启动后在浏览器中访问 **[http://127.0.0.1:8765](http://127.0.0.1:8765)**，使用期间保持该终端进程运行。

## 3. 配置模型连接

检索规划与文献评分需要配置一个语言模型（LLM）连接：

1. 点击左侧栏底部的 **设置**，进入 **模型服务** 页面。
2. 点击 **添加连接**，**类型**保持 **LLM**，选择**服务商**与**模型**：
   - 内置预设涵盖 **DeepSeek**、**阿里云百炼（千问）**、**硅基流动**、**月之暗面（Kimi）**、**智谱 AI（GLM）**、**火山方舟（豆包）**、**腾讯混元**、**百度千帆**、**魔搭社区（ModelScope）**、**OpenAI**、**Anthropic（Claude）**、**Google Gemini**、**OpenRouter**、**NVIDIA NIM** 以及本地 **Ollama**（默认 `http://127.0.0.1:11434/v1`，未开启鉴权时密钥留空）。
   - 对于支持**中国站 / 国际站**的服务商（Kimi、百炼、智谱、硅基流动、火山方舟），确认顶部站点开关与你申请 API 密钥的控制台一致（切换站点会自动同步接口地址与密钥框下方的 **获取密钥** 链接）。
   - 若使用 **自定义** 兼容接口，请展开 **高级** 核对 **接口地址**（通常以 `/v1` 结尾）与 **接口类型**（标准兼容接口选 `openai_chat`，OpenAI 官方 `/responses` 选 `openai_responses`，Claude 原生 `/v1/messages` 选 `anthropic_messages`）。
3. 输入 **API 密钥**，可点击 **测试连接** 验证连通性，确认后点击 **保存**。
4. 确认该连接已被选入页面顶部的 **默认使用 → 文献检索 → 检索与评分**。

## 4. 发起首次检索

点击左侧栏的 **文献检索**：

1. **选择数据源**：**OpenAlex**、**arXiv**、**Crossref**、**DataCite**、**PaperHub（计算机顶会）**、**国家哲学社会科学学术期刊数据库**和**中华医学期刊库**无需配置数据源密钥即可直接使用。
2. **选择检索预算**：首次检索可保持默认的 **自动** 档位，系统会根据问题复杂度选择检索规模。
3. **输入研究问题**，例如：

   > 不同资金支持机制如何影响开源软件的长期维护？

4. 点击 **开始检索**（或按 **Ctrl+Enter / ⌘+Enter**）。可在 **运行过程** 标签页实时查看意图解析、多轮检索式迭代、候选召回与模型评分进度。

::: tip 提示
跨学科检索推荐优先使用 **OpenAlex**（同时支持引用扩展）。如需高频检索，可免费申请 [OpenAlex API Key](https://openalex.org/settings/api)，并在 **设置 → 数据源设置 → OpenAlex → 配置** 中保存，以避免公共匿名限流。
:::

## 5. 查看与导出结果

任务完成后切换至 **检索结果** 标签页：

- 查看各篇文献的摘要、相关度评分与**排序理由**，支持按分数、元数据完整度、期刊分区（中科院 / JCR / CCF / 北大核心 / CSSCI）或会议录用（Oral / Spotlight）过滤。
- 点击右上角 **导出全部**（或勾选文献后点击底部 **导出所选**），可导出为 **BibTeX**、**RIS**（适用于 Zotero / EndNote）、**CSV** 或 **JSON**。
- 点击工具栏的 **计量分析**，可对本次检索获取的完整去重候选集执行年份趋势、分区分布与关键词/文献耦合网络统计；勾选 2–256 篇含摘要的文献并点击 **用所选创建综述**，即可创建[文献综述](../guide/reviews.md)。

所有检索、文献核验、计量分析与综述记录均自动保存在本机 `~/.paperseek/` 目录中，可随时从左侧栏各模块的历史列表重新打开。

## 环境诊断

若服务启动异常，或需要验证 CLI / MCP 所使用的环境变量配置，可在终端执行离线诊断命令：

~~~bash
paperseek doctor --json
~~~

遇到 HTTP 401/404/429 错误、网络代理配置或检索耗时问题时，请参见[故障排查](../reference/troubleshooting.md)。

## 下一步

- [文献核验](../guide/verification.md) — 批量粘贴或导入参考文献，跨数据库核对题名、作者、卷期年与 DOI。
- [模型与排序](../guide/models.md) — 双站点服务商端点速查、本地 Ollama 连接，以及 Embedding + Rerank 或 Decision 初排序配置。
- [数据源](../guide/sources.md) — 12 个学术数据库对比、API Key 申请地址与网络代理配置。
- [部署与运维](../self-hosting/index.md) — Docker Compose 部署、局域网与反向代理访问、数据目录备份。
