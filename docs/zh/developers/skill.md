# Agent Skill

如果你日常使用支持 **Skill** 且能执行本地终端命令的 AI Agent（如 Claude Code、Codex、Cursor、Antigravity 等），添加 PaperSeek Skill 后，Agent 就能自动按规范检查或安装独立 Python 环境、用 `doctor` 排查配置、根据课题挑选最合适的学术数据库、执行检索并帮你整理和导出文献。

所有检索均在你本机的社区版环境中运行，历史数据保存在本地，无需注册 PaperSeek 账号，也不必额外常驻 MCP 服务。

## 1. 添加 Skill

Skill 目录位于仓库的 [integrations/skills/paperseek](https://github.com/paperseek/paperseek/tree/main/integrations/skills/paperseek)：

1. 使用你所用 Agent 客户端的 Skill 导入功能添加该目录，或直接将完整的 `paperseek/` 文件夹复制到客户端规定的用户级或项目级 Skills 目录下。
2. 请保持 `SKILL.md` 与 `references/` 子目录完整放在一起（`references/` 内包含跨平台独立虚拟环境安装脚本、命令行参数说明以及 11 个数据库的选库策略）。
3. 按客户端要求刷新 Skill 列表，确认已识别到 **`paperseek`**。

*（尚未安装 PaperSeek 也没关系——可以先装好 Skill，首次对话时它会引导 Agent 在独立 Python 3.12+ 虚拟环境中完成安装。）*

## 2. 配置模型与数据源环境变量

Agent 通过子进程调用 `paperseek` 命令行工具，因此请在你的终端配置文件或 Agent 客户端的私有环境变量中设置好 `PAPERSEEK_LLM_*`（及按需使用的数据源 Key）——具体写法见[命令行环境变量配置](cli.md#1-在终端设置模型与数据源环境变量)与[配置参考](../reference/configuration.md)。

> **切勿在对话里直接发密钥：** 不要把真实 API Key 粘贴进聊天框或写进 `SKILL.md`。如果缺少某项必填配置，`paperseek doctor --json` 会指出缺失的变量名，你在本机环境补上即可。

## 3. 第一次让 Agent 帮你查文献

直接用自然语言向 Agent 布置文献调研任务，例如：

> 请用 PaperSeek Skill 帮我检索“不同资金支持机制如何影响开源软件的长期维护”的相关文献。先检查本机是否已安装（未安装则装到独立虚拟环境中）并用 `doctor` 检查配置；选 OpenAlex 检索并保存记录，把高分论文按研究结论、期刊分区/会议标签和原文链接整理给我。

Skill 会引导 Agent 依次执行：

1. 检查 `paperseek version`（优先复用已有的独立虚拟环境；若未安装，则在 Python 3.12+ 虚拟环境中安装 `"paperseek==1.0.0"`）。
2. 运行 `paperseek doctor --json` 做离线配置自检，确保不因缺配置而空跑报错。
3. 根据学科特点选定数据源（如 `openalex`、`arxiv`、`paperhub`、`pubmed`、`wanfang`、`nssd` 或 `yiigle`），调用 `paperseek search ... --output json` 执行检索。
4. 汇总 `run_id`、警告提示、结果总数，以及高相关论文的标题、作者、年份、分区标签、排序理由和链接。

## 4. 衔接本地网页工作区继续深入

由于 CLI 检索结果同样保存在 `~/.paperseek/paperseek.db` 中，你可以随时让 Agent 启动本地网页服务，到浏览器里做交互式分区筛选、文献计量、看引用图谱或起草综述：

> 帮我用同一个数据库启动 `paperseek serve`，我想在网页里看刚才那次检索的计量分析和引用图谱，另外把结果导出成可导入 Zotero 的 BibTeX 文件。

## Skill、MCP 与 HTTP API 怎么选？

| 方式 | 适用场景 |
| --- | --- |
| **Agent Skill** | Agent 具备本地终端执行权限，希望它能自主处理环境检查、选库策略并直接调用 `paperseek` CLI |
| [MCP 服务](mcp.md) | 面向 Claude Desktop 等不直接跑 Shell 命令、通过标准 MCP 工具协议调用外部能力的助手 |
| [HTTP API](api.md) | 自己编写前端面板、后端服务或业务系统对接 `/api/v1` 接口 |
