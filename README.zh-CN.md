<div align="center">
  <h1>
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/public/paperseek-lockup-dark.svg">
      <img src="docs/public/paperseek-lockup.svg" width="320" alt="PaperSeek">
    </picture>
  </h1>
  <p><strong>从问题出发，找到研究的线索。</strong></p>
  <p>开源学术文献检索、文献计量探索与基于摘要的综述起草工具。</p>
  <p>
    <a href="LICENSE"><img alt="Apache 2.0 许可" src="https://img.shields.io/badge/license-Apache%202.0-171717?style=flat-square"></a>
    <img alt="版本 1.0.0" src="https://img.shields.io/badge/version-1.0.0-171717?style=flat-square">
    <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-171717?style=flat-square">
    <img alt="Vue 3" src="https://img.shields.io/badge/frontend-Vue%203-171717?style=flat-square">
    <a href="https://modelscope.cn/studios/HongMingfeng/PaperSeek"><img alt="在魔搭体验" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fapi.paperseek.app%2Fbadges%2Fmodelscope.json&style=flat-square"></a>
  </p>
  <p><a href="https://paperseek.app/">在线体验</a> · <a href="https://docs.paperseek.app/zh/">使用文档</a> · <a href="#快速开始">快速开始</a> · <a href="README.md">English</a></p>
</div>

---

[![PaperSeek：从问题出发，找到研究的线索](docs/public/images/readme-banner-zh.png)](https://paperseek.app/)

PaperSeek 帮你把一句自然语言研究问题变成一份可追溯的文献阅读清单：自动拆解并多轮迭代检索式，从选定的学术数据库中召回候选论文（OpenAlex 支持沿引用链扩展），再按与问题的相关度逐篇打分并写出排序理由。在同一个工作区里，你可以按中科院/JCR/CCF/北大核心/CSSCI 分区和顶会录用标签筛选结果，一键导出到 Zotero 或 EndNote，也可以对召回的候选集做文献计量统计，或挑选摘要证据生成带引文溯源的综述初稿。

你可以在自己的电脑或服务器上部署社区版（无需注册账号，支持接入各类大模型 API 或本地 Ollama），也可以直接打开 [PaperSeek 在线版](https://paperseek.app/) 使用。除 Web 界面外，还提供命令行（CLI）、HTTP API、MCP 服务与 Agent Skill。

## 目录

- [核心特性](#核心特性)
- [快速开始](#快速开始)
- [工作流程](#工作流程)
- [支持的数据源](#支持的数据源)
- [模型与排序配置](#模型与排序配置)
- [文献计量与综述写作](#文献计量与综述写作)
- [CLI、MCP、HTTP API 与 Agent Skill](#climcphttp-api-与-agent-skill)
- [社区版与在线版对比](#社区版与在线版对比)
- [1.0.0 版本亮点](#100-版本亮点)
- [文档导航](#文档导航)
- [架构与参与贡献](#架构与参与贡献)
- [致谢与许可](#致谢与许可)

## 核心特性

- **直接用自然语言提问，不用手写复杂布尔式。** 用中文或英文描述研究对象、方法、群体或研究空白，PaperSeek 会转换成对应数据库的语法，并根据每轮返回结果自动扩检或收窄。
- **检索全过程透明可查。** 每轮跑了什么检索式、数据库命中多少条、引用扩展了多少篇、模型如何打分，在运行页实时可见，并完整保存在历史记录中。
- **覆盖 11 个中英文学术数据源。** 支持 OpenAlex、arXiv、Crossref、Semantic Scholar、PubMed、Google Scholar（通过 Serper）、计算机顶会（PaperHub + OpenReview）、Web of Science Starter，以及万方数据、国家哲学社会科学学术期刊数据库、中华医学期刊库。
- **主流模型即连即用。** 内置 DeepSeek、阿里云百炼（DashScope）、硅基流动（SiliconFlow）、Kimi（Moonshot）、智谱、火山引擎、腾讯混元、百度千帆、魔搭、中国科技云、OpenAI、Anthropic、Google Gemini、OpenRouter、本地 Ollama 等服务商预设。
- **自动标注期刊分区、顶会录用与开放获取链接。** 检索结果自动匹配中科院分区、JCR 分区与影响因子、CCF 推荐目录、北大核心与 CSSCI，以及顶会 Oral / Spotlight / Poster 标签；配置联系邮箱后还可通过 Unpaywall 自动补充合法的开放获取 PDF 链接。
- **顺畅衔接文献管理软件。** 全部或勾选结果可导出为 BibTeX、RIS、CSV 或 JSON，直接导入 Zotero、EndNote、JabRef。

## 快速开始

### 方式一：pip 安装（推荐本地使用）

需要 **Python 3.12+**。安装包已内置前端网页，无需安装 Node.js。

```sh
python -m pip install "paperseek==1.0.0"
paperseek serve
```

1. 浏览器打开 [http://127.0.0.1:8765](http://127.0.0.1:8765)（社区版无需注册账号）。
2. 点击左下角 **设置 → 模型 API → 添加连接**，选择你常用的模型服务商（或本地 **Ollama**），填入 API Key 后点击 **保存**。
3. 回到左侧 **文献检索**，选一个数据源（例如无需密钥即可直接检索的 **OpenAlex**、**arXiv** 或 **国家哲学社会科学学术期刊数据库**），输入研究问题即可开始。

### 方式二：Docker Compose（适合服务器或常驻部署）

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
cp .env.example .env
PAPERSEEK_VERSION=1.0.0 docker compose up -d
```

Windows PowerShell 下执行：

```powershell
Copy-Item .env.example .env
$env:PAPERSEEK_VERSION = "1.0.0"
docker compose up -d
```

默认仅在本机开放 `127.0.0.1:8765`，数据持久化保存在 `paperseek-data` 卷中。如需预填默认密钥、修改宿主机端口（`PAPERSEEK_PORT`），或通过局域网 / 反向代理域名访问（设置 `PAPERSEEK_HOST` 与 `PAPERSEEK_ALLOWED_HOSTS`），可在启动前编辑 `.env`，详见[部署与运维指南](https://docs.paperseek.app/zh/self-hosting/#network-access)。

### 方式三：ModelScope 魔搭创空间

可以在魔搭直接体验 [PaperSeek 创空间](https://modelscope.cn/studios/HongMingfeng/PaperSeek)，也可以一键复制为自己的 Docker 创空间：

<a href="https://modelscope.cn/studios/fork?target=HongMingfeng/PaperSeek"><img src="docs/public/deploy-modelscope.svg" alt="部署到 ModelScope" height="32"></a>

> **隐私提示：** 社区版面向单人使用，没有登录鉴权。Fork 部署自己的创空间时，请将其设为**私有（Private）**，避免公开访客共用你的设置、已保存密钥和检索历史。

### 方式四：从源码安装

```sh
git clone https://github.com/paperseek/paperseek.git
cd paperseek
python -m pip install ./backend
paperseek serve
```

Python 包位于 `backend/` 目录；如需修改 `web/` 下的前端代码并重新打包，请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 数据位置与配置提示

- **本地数据目录：** 默认数据库位于 `~/.paperseek/paperseek.db`，同目录下还存放检索产物 `artifacts/`、期刊分区表缓存以及加密密钥文件 `credentials.master.key`。备份或迁移时请将整个 `~/.paperseek/` 目录一并打包。
- **网页配置与环境变量：** 在网页 **设置** 中添加的模型连接、数据源密钥和网络代理会加密保存在本地数据目录中。若在终端运行 `paperseek search` 或使用 `paperseek-mcp`，请通过环境变量（`PAPERSEEK_LLM_*` 等）传入模型与数据源密钥（Docker Compose 会自动读取 `.env`，命令行直接运行时读取当前终端环境）。完整变量列表见 [.env.example](.env.example) 与[配置参考](https://docs.paperseek.app/zh/reference/configuration)。

## 工作流程

[![观看 PaperSeek 介绍视频：从研究问题到带引用的综述](docs/public/images/promo-video-poster.jpg)](https://docs.paperseek.app/videos/paperseek-promo.mp4)

*70 秒了解从提问到生成综述的完整流程，点击图片播放视频（英文界面）。*

每次检索针对**你选定的一个数据源**执行，分为四个阶段：

| 阶段 | PaperSeek 做什么 | 你可以在界面查看什么 |
| --- | --- | --- |
| 1. 检索意图与检索式 | 解析研究问题，拆解核心概念并制定首轮检索式 | 研究意图拆解与查询策略 |
| 2. 检索迭代 | 向数据源试探检索，根据返回数量和反馈扩检或收窄 | 每一轮检索式文本及数据源报告的命中数 |
| 3. 候选召回与排序 | 拉取候选分页并去重，按需做引用扩展，经初排序后交由大模型逐批打分并撰写理由 | 候选池规模、打分与写理由双进度条 |
| 4. 文献结果 | 匹配期刊分区、会议录用和开放获取链接，保存结果 | 可筛选文献卡片、多格式导出、计量与综述入口 |

> **如何看检索中的几个数字：** 数据源显示的“总命中数”可能高达数万条；PaperSeek 会按你选择的检索预算（`自动`、`快速`、`均衡`、`深入` 或 `全面`）拉取一定规模的去重候选池，再经初排序挑出最相关的候选交给大模型精细打分。

## 支持的数据源

| 数据源 | 适用场景 | 社区版密钥要求 |
| --- | --- | --- |
| OpenAlex | 跨学科综合检索，唯一支持引用关系扩展的数据源 | 建议配置（免费申请，可避免公共池限速） |
| arXiv | 计算机、物理、数学、统计、定量生物等预印本 | 无需密钥 |
| Crossref | 出版商书目元数据与 DOI 核查 | 无需密钥 |
| Semantic Scholar | 跨学科学术图谱与被引信息 | 可选（高频检索建议配置） |
| PubMed | 生物医学与生命科学文献 | NCBI Key 可选 |
| Google Scholar（通过 Serper） | 借助 Serper API 检索谷歌学术结果 | 需要 Serper Key |
| PaperHub（含 OpenReview 补充） | 计算机顶会论文（ICLR / ICML / NeurIPS / AAAI 等），带 Oral / Spotlight / Poster 标签 | 无需密钥 |
| Web of Science Starter | Clarivate WoS 核心合集检索 | 需要 Clarivate Key |
| 万方数据 | 中文期刊论文、学位论文与会议论文 | 需要万方 AppKey |
| 国家哲学社会科学学术期刊数据库 | 中文人文社科期刊题录与摘要 | 无需密钥 |
| 中华医学期刊库 | 中华医学会系列期刊题录与摘要 | 无需密钥 |

- **中文库原生中文检索：** 检索万方、国家哲社科和中华医学期刊库时，无论你用中文还是英文提问，系统都会直接用中文学术术语构建检索计划和检索式。
- **多 Key 轮询与网络代理：** OpenAlex 与 Serper 支持填入多个 Key 自动轮询；若所在网络访问模型或国外数据源受限，可在 **设置 → 通用 → 网络代理** 中按需为模型或数据源开启 HTTP(S) 代理。
- 各数据源特点与免费 Key 申请入口见[数据源指南](https://docs.paperseek.app/zh/guide/sources)。

## 模型与排序配置

主语言模型（LLM）负责规划检索式、评估文献相关度以及撰写综述。添加连接时请根据服务商选择对应的接口协议：

| 协议名称 | 配置值 | 常见适用服务商 |
| --- | --- | --- |
| OpenAI 兼容 Chat Completions | `openai_chat` | DeepSeek、硅基流动、阿里云百炼、Kimi、智谱、火山引擎、魔搭、OpenRouter、Gemini 兼容接口、本地 Ollama / vLLM 等绝大多数服务 |
| OpenAI Responses | `openai_responses` | OpenAI 官方 `/v1/responses` 接口 |
| Anthropic Messages | `anthropic_messages` | Anthropic Claude 官方接口及兼容 Anthropic 协议的服务 |

在把候选文献送给主模型逐篇打分之前，**候选初排序**负责从较大的召回池中筛出重点文献：

- **本地融合（默认）：** 结合词项匹配、本地哈希语义特征与多通道召回名次，开箱即用，无需额外配置 API。
- **Embedding + Rerank：** 调用外部向量模型（及可选的重排模型）对候选做语义精筛。
- **System One 决策（如 Jev）：** 调用 TypeSafe Jev（`jev-latest`）或硅基流动决策模型（如 `SemIf`），先对最多 2 倍预算的候选快速做相关性初筛，再交由主模型评分。

详细连接示例见[模型与排序指南](https://docs.paperseek.app/zh/guide/models)。

## 文献计量与综述写作

- **文献计量：** 选择任意一次已完成的检索，直接对本次实际抓回并去重的完整候选集做统计分析——涵盖发表年份趋势、期刊分区分布（中科院 / JCR / CCF）、高频作者、机构与国家/地区，并可按需生成关键词共现网络与文献耦合网络，无需额外消耗大模型额度。详见[文献计量](https://docs.paperseek.app/zh/guide/bibliometrics)。
- **文献综述（实验性）：** 先设定综述主题与篇幅，从检索结果中勾选 2–256 篇有摘要的论文（或让模型**按主题自动挑选**），确认或手动调整章节大纲后逐节生成正文。正文中的每处引用都关联到来源摘要原句，未纳入大纲或未被引用的文献会逐篇列出理由，完成后支持导出 **Markdown、Word（`.docx`）和 BibTeX**。综述基于论文摘要和题录生成，正式引用前请务必核对原文全文。详见[文献综述指南](https://docs.paperseek.app/zh/guide/reviews)。

## CLI、MCP、HTTP API 与 Agent Skill

### 命令行（CLI）

在终端环境中配置好 `PAPERSEEK_LLM_*` 等环境变量后，可直接诊断配置或执行检索：

```sh
paperseek doctor --json
paperseek search "不同资金支持机制如何影响开源软件的长期维护？" --source openalex --search-budget medium --output json
```

共提供 6 个子命令：`serve`、`worker`、`search`、`doctor`、`migrate`、`version`。

### Model Context Protocol（MCP）

在同一 Python 环境中安装版本一致的 `paperseek-mcp`，即可接入 Claude Desktop、Cursor、VS Code、Windsurf 等支持 MCP 的客户端：

```sh
python -m pip install "paperseek-mcp==1.0.0"
paperseek-mcp --transport stdio
```

提供查看数据源、发起持久化检索、查询进度、分页读取结果、读取引用图谱、取消任务以及导出 JSON / CSV / BibTeX / RIS 等工具，也支持 Streamable HTTP 模式。

### HTTP API

`paperseek serve` 启动后，本地接口位于 `/api/v1`，完整接口定义可访问 `/openapi.json` 查看。

### Agent Skill

将仓库中的 [integrations/skills/paperseek](integrations/skills/paperseek) 目录添加到 Claude Code、Codex、Cursor、Antigravity 等支持本地命令与 Skill 的 Agent 中，Agent 即可按规范检查或安装独立社区版环境、调用 `paperseek doctor` 排查配置、执行检索并整理文献。

[命令行指南](https://docs.paperseek.app/zh/developers/cli) · [MCP 接入指南](https://docs.paperseek.app/zh/developers/mcp) · [HTTP API](https://docs.paperseek.app/zh/developers/api) · [Agent Skill 指南](https://docs.paperseek.app/zh/developers/skill)

## 社区版与在线版对比

社区版与在线版共用同一套检索引擎和前端界面，主要区别在于数据存放位置和模型提供方式：

| | 社区版（Community） | 在线版（PaperSeek Online） |
| --- | --- | --- |
| 运行位置 | 你自己的电脑或服务器 | [paperseek.app](https://paperseek.app/) 托管网站 |
| 账号要求 | 无需账号 | 保存历史、计量和综述需登录（未登录可用自带密钥做单次临时检索） |
| 模型来源 | 自己配置的 API Key 或本机/局域网模型（如 Ollama、vLLM） | **PaperSeek 服务**（公测期间每日赠送 20 免费积分）或**自带密钥**（仅限公网接口） |
| 数据存储 | 本地 SQLite 数据库与文件（`~/.paperseek/`） | 按登录账号隔离的云端存储 |

[阅读在线版指南 →](https://docs.paperseek.app/zh/online/)

## 1.0.0 版本亮点

PaperSeek 1.0 对底层任务架构和工作区界面进行了全面重构：

- **三合一工作区：** 文献检索、文献计量、文献综述集成在可折叠侧栏中，各自独立保存历史；模型、数据源、网络代理与本地数据统一在设置页管理。
- **持久化并发任务：** 默认支持最多 4 个检索与综述任务并行（可通过 `PAPERSEEK_MAX_CONCURRENT_RUNS` 调整），支持检查点恢复、随时取消，以及打分与排序理由并行批处理。
- **零结果智能重试与全局节流：** 零命中检索会在核对核心研究意图的前提下最多自动调整重试两次；同一进程内所有任务共享数据源限速冷却，稳定性更高。
- **期刊分区、中文核心与开放获取链接：** 自动标注中科院、JCR、CCF（数据来自 [ShowJCR](https://github.com/hitfyd/ShowJCR)）、北大核心与 CSSCI、顶会 Oral/Spotlight/Poster，并支持通过 Unpaywall 查找合法开放获取 PDF。
- **三大中文数据库：** 新增万方数据、国家哲社科期刊库、中华医学期刊库，全程使用中文规划检索式。
- **文献管理软件直导与可核查综述：** 支持 BibTeX / RIS 导出；综述支持按主题自动选文（上限 256 篇）、大纲编辑、排除理由核对与摘要原句溯源。

早期 `1.0.0-beta*` 用户可直接原地升级（`pip install -U "paperseek==1.0.0"`）。从 `0.2.x` 升级需使用 Python 3.12+ 并按[升级指南](https://docs.paperseek.app/zh/self-hosting/upgrade)执行一次数据迁移。各版本完整变更见[更新日志](https://docs.paperseek.app/zh/changelog)。

## 文档导航

| 上手与日常使用 | 部署与开发集成 |
| --- | --- |
| [本地快速开始](https://docs.paperseek.app/zh/get-started/local) | [模型与排序](https://docs.paperseek.app/zh/guide/models) |
| [检索文献流程](https://docs.paperseek.app/zh/guide/search) | [数据源配置](https://docs.paperseek.app/zh/guide/sources) |
| [结果筛选、分区与导出](https://docs.paperseek.app/zh/guide/results) | [部署与运维](https://docs.paperseek.app/zh/self-hosting/) |
| [文献计量](https://docs.paperseek.app/zh/guide/bibliometrics) · [引用图谱](https://docs.paperseek.app/zh/guide/citation-map) | [环境变量与配置参考](https://docs.paperseek.app/zh/reference/configuration) |
| [文献综述（实验性）](https://docs.paperseek.app/zh/guide/reviews) | [故障排查与常见问题](https://docs.paperseek.app/zh/reference/troubleshooting) |

[English documentation](https://docs.paperseek.app/) · [中文文档](https://docs.paperseek.app/zh/)

## 架构与参与贡献

PaperSeek 采用**模块化单体 + 持久化任务执行器**架构，将检索算法、任务编排与本地适配解耦：

```text
Web 界面 / CLI / HTTP API / MCP
               │
         paperseek_app ────→ paperseek_core
               │             检索式规划、多路召回、排序、数据源与模型协议
               ▼
     paperseek_community     SQLite 持久化、本地产物、FastAPI 服务与 CLI
```

- **`paperseek_core`：** 纯研究工作流与数据源/模型客户端，不依赖 Web 框架、账号系统或具体数据库。
- **`paperseek_app`：** 负责任务提交、租约领取、取消、检查点恢复与存储接口抽象。
- **`paperseek_community`：** 提供本地 SQLite、文件产物、FastAPI 路由、命令行与预构建前端资源，统一打包进单个 `paperseek` wheel。

欢迎提交文档改进、可复现的 Bug 报告、数据源适配优化或功能 PR！本地开发环境搭建与测试命令见 [CONTRIBUTING.md](CONTRIBUTING.md)，社区行为准则见 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)，安全问题私密反馈见 [SECURITY.md](SECURITY.md)。

## 致谢与许可

PaperSeek 基于 Python、FastAPI、httpx、Vue 3 与 Vite 构建，文档站使用 VitePress，界面风格参考 [shadcn/ui](https://ui.shadcn.com/)。

感谢以下开源项目与数据维护者的工作：

- [paper-search-pro](https://github.com/O0000-code/paper-search-pro)（Apache-2.0）：期刊分区匹配与 OpenReview 录用判定逻辑参考其设计并重写。
- [PaperHub](https://github.com/Yupu-Wang/paper-hub)：提供带 Oral / Spotlight / Poster 标签的计算机顶会论文索引，经作者授权集成。
- [ShowJCR](https://github.com/hitfyd/ShowJCR)：提供中科院分区表、JCR 与 CCF 推荐目录数据，在运行时按需下载。
- [paper-search-cli](https://github.com/dr-dumpling/paper-search-cli)：启发了命令行交互与文献检索工作流设计。
- [openclaw-paper-search](https://github.com/Lloyd-Jahn/openclaw-paper-search)：启发了文献检索工具的组织方式。
- [wosstarter_python_client](https://github.com/clarivate/wosstarter_python_client)：参考了 Web of Science Starter API 的调用方式。

第三方依赖与署名清单见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

项目代码采用 [Apache-2.0](LICENSE) 许可证发布；各学术数据源与外部 API 的内容及调用遵循对应服务方的使用条款。
