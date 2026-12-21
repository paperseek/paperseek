<div align="center">
  <h1>
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/public/paperseek-lockup-dark.svg">
      <img src="docs/public/paperseek-lockup.svg" width="320" alt="PaperSeek">
    </picture>
  </h1>
  <p><strong>从问题出发，找到研究的线索。</strong></p>
  <p>开源学术文献检索、文献计量分析与基于摘要的综述生成工具。</p>
  <p>
    <a href="LICENSE"><img alt="Apache 2.0 许可" src="https://img.shields.io/badge/license-Apache%202.0-171717?style=flat-square"></a>
    <img alt="版本 1.0.0" src="https://img.shields.io/badge/version-1.0.0-171717?style=flat-square">
    <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-171717?style=flat-square">
    <img alt="Vue 3" src="https://img.shields.io/badge/frontend-Vue%203-171717?style=flat-square">
    <a href="https://modelscope.cn/studios/HongMingfeng/PaperSeek"><img alt="在魔搭体验" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fapi.paperseek.app%2Fbadges%2Fmodelscope.json&style=flat-square"></a>
  </p>
  <p><a href="https://paperseek.app/">在线体验</a> · <a href="https://docs.paperseek.app/zh/">官方文档</a> · <a href="#快速开始">快速开始</a> · <a href="README.md">English</a></p>
</div>

---

[![PaperSeek：从问题出发，找到研究的线索](docs/public/images/readme-banner-zh.png)](https://paperseek.app/)

PaperSeek 是一款面向学术调研场景的开源文献研究工作区。输入自然语言研究问题后，系统会自动拆解检索意图并多轮迭代检索式，从指定的学术数据库中召回候选文献（OpenAlex 支持引用链扩展），再由语言模型逐篇评估相关度并生成排序理由。在统一工作区中，用户可按期刊分区与会议录用标签筛选结果、导出至文献管理软件，对召回候选集执行文献计量统计，或基于摘要证据生成带引文溯源的综述草稿。

支持在本地计算机或服务器部署社区版（无需注册账号，支持接入主流大模型 API 或本地 Ollama），也可直接访问 [PaperSeek 在线版](https://paperseek.app/)。除 Web 界面外，同时提供命令行（CLI）、HTTP API、MCP 服务与 Agent Skill。

## 目录

- [核心功能](#核心功能)
- [快速开始](#快速开始)
- [检索流程](#检索流程)
- [支持的数据源](#支持的数据源)
- [模型与排序](#模型与排序)
- [文献核验](#文献核验)
- [文献计量与综述](#文献计量与综述)
- [CLI、MCP、HTTP API 与 Agent Skill](#climcphttp-api-与-agent-skill)
- [社区版与在线版对比](#社区版与在线版对比)
- [1.0.0 版本更新](#100-版本更新)
- [文档导航](#文档导航)
- [架构与贡献](#架构与贡献)
- [致谢与许可](#致谢与许可)

## 核心功能

- **自然语言检索规划**：使用中文或英文描述研究对象、方法、群体或研究问题，系统自动构建符合目标数据库语法的检索式，并根据返回结果多轮调整检索范围。
- **检索过程可观测**：实时展示每轮检索式、数据源命中数、引用扩展进度与模型评分批次，所有记录均持久化保存以供复查。
- **12 个中英文学术数据源**：集成 OpenAlex、arXiv、Crossref、DataCite、Semantic Scholar、PubMed、Google Scholar（通过 Serper）、计算机顶会（PaperHub + OpenReview）、Web of Science Starter，以及万方数据、国家哲学社会科学学术期刊数据库、中华医学期刊库。
- **多模型协议与预设**：内置 DeepSeek、阿里云百炼（DashScope）、硅基流动（SiliconFlow）、Moonshot、智谱、火山引擎、腾讯混元、百度千帆、魔搭、中国科技云、OpenAI、Anthropic、Google Gemini、OpenRouter 及本地 Ollama 等服务商预设。
- **期刊分区、会议录用与开放获取链接**：结果自动匹配中科院分区、JCR 分区与影响因子、CCF 推荐目录、北大核心与 CSSCI，以及顶会 Oral / Spotlight / Poster 标签；配置联系邮箱后可通过 Unpaywall 查询合法开放获取 PDF 链接。
- **标准题录格式导出**：支持将全量或所选结果导出为 BibTeX、RIS、CSV 或 JSON，可直接导入 Zotero、EndNote、JabRef。

## 快速开始

### 方式一：通过 pip 安装（推荐本地使用）

环境要求：**Python 3.12 或更高版本**。安装包已内置前端静态资源，运行无需安装 Node.js。

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

1. 在浏览器中访问 [http://127.0.0.1:8765](http://127.0.0.1:8765)（社区版无需注册账号）。
2. 打开左下角 **设置 → 模型 API → 添加连接**，选择模型服务商（或本地 **Ollama**），填写 API Key 并点击 **保存**。
3. 进入左侧 **文献检索**，选择数据源（如无需配置密钥的 **OpenAlex**、**arXiv** 或 **国家哲学社会科学学术期刊数据库**），输入研究问题并开始检索。

### 方式二：通过 Docker Compose 部署

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.0.0 docker compose up -d
```

Windows PowerShell 环境：

```powershell
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.0.0"
docker compose up -d
```

服务默认监听 `127.0.0.1:8765`，数据持久化在 `paperseek-data` 卷中。如需预置默认密钥、修改宿主机映射端口（`PAPERSEEK_PORT`），或通过局域网与反向代理域名访问（配置 `PAPERSEEK_HOST` 与 `PAPERSEEK_ALLOWED_HOSTS`），请在启动前编辑 `.env`，详见[部署与运维指南](https://docs.paperseek.app/zh/self-hosting/#network-access)。

### 方式三：ModelScope 创空间

可直接在魔搭社区体验 [PaperSeek 创空间](https://modelscope.cn/studios/HongMingfeng/PaperSeek)，或将其复制为个人 Docker 创空间：

<a href="https://modelscope.cn/studios/fork?target=HongMingfeng/PaperSeek"><img src="docs/public/deploy-modelscope.svg" alt="部署到 ModelScope" height="32"></a>

> **注意：** 社区版按单用户环境设计，不包含登录鉴权。复制部署创空间时请将可见性设为**私有（Private）**，以免公开访问者共享配置、密钥与检索历史。

### 方式四：从源码安装

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

Python 包位于 `backend/` 目录；如需修改 `web/` 目录下的前端源码并重新构建，请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 数据存储与配置说明

- **本地数据目录**：默认数据库路径为 `~/.paperseek/paperseek.db`，同级目录存放检索产物 `artifacts/`、期刊分区表缓存以及凭据加密主密钥 `credentials.master.key`。备份或迁移时请完整保留整个 `~/.paperseek/` 目录。
- **配置生效方式**：在 Web 界面 **设置** 中保存的模型连接、数据源密钥与网络代理会加密存储在本地数据目录中。使用终端命令 `paperseek search` 或 `paperseek-mcp` 时，请通过进程环境变量（`PAPERSEEK_LLM_*` 等）提供凭据；Docker Compose 会自动加载 `.env` 文件，直接执行 CLI 命令则读取当前 Shell 环境。完整变量定义见 [.env.example](.env.example) 与[配置参考](https://docs.paperseek.app/zh/reference/configuration)。

## 检索流程

[![观看 PaperSeek 介绍视频：从研究问题到带引用的综述](docs/public/images/promo-video-poster.jpg)](https://docs.paperseek.app/videos/paperseek-promo.mp4)

*70 秒产品流程演示，点击图片播放视频（英文界面）。*

单次检索针对**所选的一个数据源**执行，包含四个阶段：

| 阶段 | 处理过程 | 界面展示内容 |
| --- | --- | --- |
| 1. 检索意图与检索式 | 解析研究问题，提取核心概念并生成初始检索式 | 研究意图拆解与查询计划 |
| 2. 检索迭代 | 执行试探查询，根据返回数量与数据源反馈扩检或收窄 | 各轮检索式文本及数据源命中数 |
| 3. 候选召回与排序 | 获取候选分页并去重，按需执行引用扩展，经初排序后由语言模型批量评分并生成排序理由 | 候选池数量、评分与排序理由进度 |
| 4. 文献结果 | 匹配期刊分区、会议录用与开放获取链接，保存结果 | 文献卡片列表、筛选导出、计量与综述入口 |

> **说明：** 数据源报告的“总命中数”为外部索引的匹配总量；PaperSeek 会按所选检索预算（`自动`、`快速`、`均衡`、`深入` 或 `全面`）获取一定规模的去重候选集，经初排序筛选后将高相关候选提交至语言模型进行精细评分。

## 支持的数据源

| 数据源 | 适用场景 | 社区版密钥要求 |
| --- | --- | --- |
| OpenAlex | 跨学科综合检索，支持前向与后向引用扩展 | 建议配置（免费申请，可避免公共匿名池限流） |
| arXiv | 计算机、物理、数学、统计、定量生物等预印本 | 无需密钥 |
| Crossref | 出版商书目元数据与 DOI 校验 | 无需密钥 |
| DataCite | 有 DOI 的数据集、软件与研究成果 | 无需密钥 |
| Semantic Scholar | 跨学科学术图谱与被引元数据 | 可选（高频检索建议配置） |
| PubMed | 生物医学与生命科学文献 | NCBI Key 可选 |
| Google Scholar（通过 Serper） | 通过 Serper API 检索 Google Scholar | 需配置 Serper Key |
| PaperHub（含 OpenReview 补充） | 计算机顶会论文（ICLR / ICML / NeurIPS / AAAI 等），含 Oral / Spotlight / Poster 标签 | 无需密钥 |
| Web of Science Starter | Clarivate WoS 核心合集检索 | 需配置 Clarivate Key |
| 万方数据 | 中文期刊论文、学位论文与会议论文 | 需配置万方 AppKey |
| 国家哲学社会科学学术期刊数据库 | 中文哲学社会科学期刊题录与摘要 | 无需密钥 |
| 中华医学期刊库 | 中华医学会系列期刊题录与摘要 | 无需密钥 |

- **中文数据库查询规划**：检索万方数据、国家哲学社会科学学术期刊数据库和中华医学期刊库时，系统统一采用中文学术术语构建检索计划与检索式。
- **多密钥轮询与网络代理**：OpenAlex 与 Serper 支持配置多个密钥自动轮换；如网络环境访问外部模型或数据源受限，可在 **设置 → 通用 → 网络代理** 中配置 HTTP(S) 代理。
- 详细配置与密钥申请地址参见[数据源指南](https://docs.paperseek.app/zh/guide/sources)。

## 模型与排序

主语言模型（LLM）负责检索式规划、相关性评分与综述撰写。添加连接时请按服务商接口规范选择对应协议：

| 协议名称 | 配置值 | 适用服务商示例 |
| --- | --- | --- |
| OpenAI 兼容 Chat Completions | `openai_chat` | DeepSeek、硅基流动、阿里云百炼、Moonshot、智谱、火山引擎、魔搭、OpenRouter、Gemini 兼容接口、本地 Ollama / vLLM 等 |
| OpenAI Responses | `openai_responses` | OpenAI 官方 `/v1/responses` 接口 |
| Anthropic Messages | `anthropic_messages` | Anthropic Claude 官方接口及兼容 Anthropic 协议的服务 |

在候选文献进入主语言模型评分前，**候选初排序**用于从大规模召回池中筛选重点文献：

- **本地融合（默认）**：结合词项匹配、本地哈希语义特征与多路召回名次，无需配置额外接口。
- **Embedding + Rerank**：调用外部向量模型及可选的重排序模型进行稠密语义筛选。
- **System One 决策（如 Jev）**：调用 TypeSafe Jev（`jev-latest`）或硅基流动决策模型（如 `SemIf`），对最多 2 倍预算的候选集执行快速初筛，再交由主模型评分。

详细配置说明参见[模型与排序指南](https://docs.paperseek.app/zh/guide/models)。

## 文献核验

从侧栏打开**文献核验**（`/verification`）。可逐行粘贴 APA、MLA、Chicago、GB/T 7714、Vancouver 或 AMA 引文，粘贴 BibTeX，或导入 TXT、BibTeX、RIS、CSV、TSV 和 Excel（.xlsx）文件。每批最多 500 条、5 MiB。表格一行一条，可使用完整引文列，也可将题名、作者、年份、DOI 等分列填写。选择工作表或引文列后，先预览并修正解析结果，再开始核验。

DOI 由 Crossref 和 DataCite 查询，arXiv 编号和 PMID 分别由 arXiv、PubMed 查询。按题名检索时，还会根据语种和文献类型选择 OpenAlex、Semantic Scholar、NSSD 和万方（需配置密钥）。展开每条结果可比较原引文与各来源记录，并查看证据链接。即使通过题名找回正确文献，系统也会保留错误标识符指向的记录。

可选择将难以识别的引文原文交给默认模型解析。核验期间可暂停、继续或重试。离开页面前，请将结果导出为 CSV 或 JSON。

## 文献计量与综述

- **文献计量**：基于已完成检索实际获取并去重的完整候选集，统计发表年份趋势、期刊分区分布（中科院 / JCR / CCF）、高频作者、机构与国家/地区，支持按需计算关键词共现网络与文献耦合网络，无需额外调用语言模型。详见[文献计量](https://docs.paperseek.app/zh/guide/bibliometrics)。
- **文献综述（实验性）**：设定综述主题与篇幅后，从检索结果中选择 2–256 篇含摘要的文献（或使用**按主题自动挑选**），审阅并编辑章节大纲，再逐节生成正文。每处引用均关联至来源摘要原句，未纳入大纲或未引用的文献均记录原因，支持导出 **Markdown、Word（`.docx`）和 BibTeX**。由于综述基于摘要与题录生成，正式引用前请结合原文全文核实。详见[文献综述](https://docs.paperseek.app/zh/guide/reviews)。

## CLI、MCP、HTTP API 与 Agent Skill

### 命令行（CLI）

在进程环境中设置 `PAPERSEEK_LLM_*` 等环境变量后，可在终端执行配置诊断或文献检索：

```sh
paperseek doctor --json
paperseek search "不同资金支持机制如何影响开源软件的长期维护？" --source openalex --search-budget medium --output json
```

CLI 共提供 6 个子命令：`serve`、`worker`、`search`、`doctor`、`migrate`、`version`。

### Model Context Protocol（MCP）

在同一 Python 环境中安装版本一致的 `paperseek-mcp`，即可接入 Claude Desktop、Cursor、VS Code、Windsurf 等 MCP 客户端：

```sh
python -m pip install "paperseek-mcp==1.0.0"
paperseek-mcp --transport stdio
```

支持列出数据源、提交检索、查询任务状态、分页读取结果与引用图谱、取消任务以及导出 JSON / CSV / BibTeX / RIS，同时提供 Streamable HTTP 传输模式。

### HTTP API

启动 `paperseek serve` 后，版本化 REST 与 SSE 接口位于 `/api/v1`，完整 OpenAPI Schema 可通过 `/openapi.json` 获取。

### Agent Skill

将仓库中的 [integrations/skills/paperseek](integrations/skills/paperseek) 目录添加至支持本地命令与 Skill 的 Agent 客户端（如 Claude Code、Codex、Cursor、Antigravity），可引导 Agent 自动检查或安装独立虚拟环境、执行 `paperseek doctor` 诊断、发起检索并整理结果。

[命令行指南](https://docs.paperseek.app/zh/developers/cli) · [MCP 接入指南](https://docs.paperseek.app/zh/developers/mcp) · [HTTP API](https://docs.paperseek.app/zh/developers/api) · [Agent Skill 指南](https://docs.paperseek.app/zh/developers/skill)

## 社区版与在线版对比

社区版与在线版共用同一套检索引擎与前端工作区，主要区别在于数据存储位置与模型提供方式：

| 对比项 | 社区版（Community） | 在线版（PaperSeek Online） |
| --- | --- | --- |
| 运行环境 | 本地计算机或自有服务器 | [paperseek.app](https://paperseek.app/) 托管服务 |
| 账号要求 | 无需账号 | 保存历史、计量与综述需登录（未登录支持使用自带密钥执行单次临时检索） |
| 模型接入 | 用户自行配置的 API Key 或本地/局域网模型（Ollama、vLLM 等） | **PaperSeek 服务**（公测期间每日 20 免费积分）或**自带密钥**（限公网接口） |
| 数据存储 | 本地 SQLite 数据库与文件（`~/.paperseek/`） | 按账户隔离的云端存储 |

[在线版使用指南 →](https://docs.paperseek.app/zh/online/)

## 1.0.0 版本更新

PaperSeek 1.0 对任务执行架构与工作区界面进行了全面重构：

- **统一工作区**：文献检索、文献计量、文献综述集成于可折叠侧栏，各自维护独立历史；模型、数据源、网络代理与本地数据统一在设置页管理。
- **持久化并发任务**：默认支持最多 4 个检索与综述任务并发执行（可通过 `PAPERSEEK_MAX_CONCURRENT_RUNS` 配置），支持检查点恢复、任务取消，以及评分与排序理由并行批处理。
- **零结果自动重试与共享节流**：零命中检索会在校验核心检索意图的前提下最多自动重试两次；同一进程内所有任务共享数据源限流冷却。
- **期刊分区、中文核心与开放获取链接**：支持标注中科院分区、JCR、CCF（数据来自 [ShowJCR](https://github.com/hitfyd/ShowJCR)）、北大核心与 CSSCI、顶会 Oral / Spotlight / Poster，并支持通过 Unpaywall 查询开放获取 PDF 链接。
- **中文学术数据库**：新增万方数据、国家哲学社会科学学术期刊数据库、中华医学期刊库，采用中文构建检索计划与检索式。
- **题录导出与可核查综述**：支持 BibTeX / RIS 导出；综述支持按主题自动选文（上限 256 篇）、大纲编辑、排除理由核对与摘要原句溯源。

早期 `1.0.0-beta*` 版本可直接原地升级（`pip install -U "paperseek==1.0.0"`）。从 `0.2.x` 升级需使用 Python 3.12+ 并按[升级指南](https://docs.paperseek.app/zh/self-hosting/upgrade)执行一次性数据迁移。详细变更记录见[更新日志](https://docs.paperseek.app/zh/changelog)。

## 文档导航

| 快速上手与使用指南 | 部署与开发集成 |
| --- | --- |
| [本地快速开始](https://docs.paperseek.app/zh/get-started/local) | [模型与排序](https://docs.paperseek.app/zh/guide/models) |
| [文献检索](https://docs.paperseek.app/zh/guide/search) | [数据源配置](https://docs.paperseek.app/zh/guide/sources) |
| [结果与历史](https://docs.paperseek.app/zh/guide/results) | [部署与运维](https://docs.paperseek.app/zh/self-hosting/) |
| [文献计量](https://docs.paperseek.app/zh/guide/bibliometrics) · [引用图谱](https://docs.paperseek.app/zh/guide/citation-map) | [配置参考](https://docs.paperseek.app/zh/reference/configuration) |
| [文献综述（实验性）](https://docs.paperseek.app/zh/guide/reviews) | [故障排查](https://docs.paperseek.app/zh/reference/troubleshooting) |

[English documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/)

## 架构与贡献

PaperSeek 采用**模块化单体与持久化任务执行器**架构，将检索算法、任务编排与存储适配分层解耦：

```text
Web 界面 / CLI / HTTP API / MCP
               │
         paperseek_app ────→ paperseek_core
               │             检索式规划、多路召回、排序、数据源与模型协议
               ▼
     paperseek_community     SQLite 存储、本地产物、FastAPI 服务与 CLI
```

- **`paperseek_core`**：实现检索工作流与数据源/模型客户端，不依赖 Web 框架、身份认证或具体数据库。
- **`paperseek_app`**：管理任务提交、Worker 租约、取消、检查点恢复与存储端口抽象。
- **`paperseek_community`**：提供本地 SQLite 存储、产物目录、FastAPI 路由、命令行与预构建前端静态资源，统一打包为单个 `paperseek` wheel。

欢迎提交文档修订、可复现的 Issue、数据源适配改进或功能 PR。本地开发与测试命令参见 [CONTRIBUTING.md](CONTRIBUTING.md)，社区行为准则参见 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)，安全漏洞私密报告参见 [SECURITY.md](SECURITY.md)。

## 云基础设施合作伙伴

<a href="https://discover.vultr.com/open-source">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/public/vultr-dark.svg">
    <img src="docs/public/vultr.svg" width="134" alt="Vultr">
  </picture>
</a>

感谢 Vultr 通过[开源项目赞助计划](https://discover.vultr.com/open-source-credits)为 PaperSeek 提供云服务额度。

## 致谢与许可

PaperSeek 基于 Python、FastAPI、httpx、Vue 3 与 Vite 构建，文档站使用 VitePress，界面设计参考 [shadcn/ui](https://ui.shadcn.com/)。

感谢以下开源项目与数据维护者的工作：

- [paper-search-pro](https://github.com/O0000-code/paper-search-pro)（Apache-2.0）：期刊分区匹配与 OpenReview 录用判定逻辑参考其设计并重写。
- [PaperHub](https://github.com/Yupu-Wang/paper-hub)：提供带 Oral / Spotlight / Poster 标签的计算机顶会论文索引，经作者授权集成。
- [ShowJCR](https://github.com/hitfyd/ShowJCR)：提供中科院分区表、JCR 与 CCF 推荐目录数据，在运行时按需下载。
- [paper-search-cli](https://github.com/dr-dumpling/paper-search-cli)：启发了命令行交互与文献检索工作流设计。
- [openclaw-paper-search](https://github.com/Lloyd-Jahn/openclaw-paper-search)：启发了文献检索工具的组织方式。
- [wosstarter_python_client](https://github.com/clarivate/wosstarter_python_client)：参考了 Web of Science Starter API 的调用方式。

感谢以下项目公开源码与文献处理方法，为文献核验提供了设计参考。

- [RefChecker](https://github.com/markrussinovich/refchecker) 启发了模型辅助提取与来源证据核验的分工。
- [paper-preflight](https://github.com/Fanglei-Liu/paper-preflight) 为标识符直查、题名补查和同名文献消歧提供了参考。
- [refaudit](https://github.com/uw-share-lab/refaudit) 启发了对未找到记录和服务不可用的区分，以及标识符冲突证据的保留。
- [AnyStyle](https://github.com/inukshuk/anystyle) 为引文字段解析与规范化分步处理提供了参考。

第三方依赖与署名说明参见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

代码采用 [Apache-2.0](LICENSE) 许可证发布；各外部数据源与 API 的内容及访问遵循对应提供方的服务条款。
