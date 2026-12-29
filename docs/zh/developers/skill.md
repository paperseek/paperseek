# Agent Skill

在支持 **Skill** 且具备本地命令执行能力的 AI Agent（如 Claude Code、Codex、Cursor、Antigravity 等）中添加 PaperSeek Skill 后，可引导 Agent 自动完成环境检查、独立虚拟环境安装、配置诊断、数据源选择、文献检索及结果导出。

所有检索均在本机社区版环境中执行，数据保存在本地存储中，无需注册 PaperSeek 账号，也无需启动 MCP 服务。

## 1. 添加 Skill

Skill 目录位于仓库的 [integrations/skills/paperseek](https://github.com/paperseek/paperseek/tree/main/integrations/skills/paperseek)：

1. 通过 Agent 客户端的 Skill 安装入口添加该目录，或将完整的 `paperseek/` 文件夹复制到客户端规定的用户级或项目级 Skills 目录。
2. 保持 `SKILL.md` 与 `references/` 子目录在同一层级（`references/` 包含跨平台虚拟环境安装步骤、CLI 参数契约及 12 个数据库的选型规则）。
3. 按客户端要求刷新 Skill 列表，确认已识别到名称 **`paperseek`**。

*（可在安装 PaperSeek 前预先添加该 Skill；首次调用时，Skill 会引导 Agent 在独立的 Python 3.12+ 虚拟环境中完成安装。）*

## 2. 配置模型与数据源环境变量

Agent 通过子进程调用 `paperseek` 命令行工具，请在本地终端环境或 Agent 客户端的私有环境变量配置中设置 `PAPERSEEK_LLM_*`（及按需配置的数据源密钥），配置格式参见[命令行环境变量配置](cli.md#环境变量配置)与[配置参考](../reference/configuration.md)。

::: warning 密钥安全提示
请勿在聊天对话或 `SKILL.md` 文件中写入真实 API Key。若缺少必要配置，`paperseek doctor --json` 会返回缺失的环境变量名称，在本地环境补充即可。
:::

## 3. 执行首次检索

直接向 Agent 描述具体的研究调研任务，例如：

> 请使用 PaperSeek Skill 检索“不同资金支持机制如何影响开源软件的长期维护”的相关文献。先检查本地安装状态（若未安装则在独立虚拟环境中安装）并通过 `doctor` 验证配置；选择 OpenAlex 执行检索并保存记录，汇总高相关论文的研究结论、期刊分区/会议标签及来源链接。

Skill 引导的执行步骤：

1. 检查 `paperseek version`（优先复用已有的独立虚拟环境；若缺失则在 Python 3.12+ 虚拟环境中安装 `"paperseek==1.2.0rc2"`）。
2. 执行 `paperseek doctor --json` 进行离线配置校验，确保必需的模型或数据源参数已就绪。
3. 按学科领域选择数据源（如 `openalex`、`arxiv`、`paperhub`、`pubmed`、`wanfang`、`nssd` 或 `yiigle`），调用 `paperseek search ... --output json` 执行检索。
4. 输出 `run_id`、警告信息、结果数量，以及高相关论文的标题、作者、年份、分区标签、排序理由与链接。

## 4. 衔接本地 Web 工作区

由于 CLI 检索记录同样保存在 `~/.paperseek/paperseek.db` 中，可让 Agent 启动本地 Web 服务，在浏览器中对同一条记录执行分区筛选、文献计量、引用图谱浏览或综述生成：

> 使用同一数据库路径启动 `paperseek serve`，以便在浏览器中查看刚才保存的检索记录，并将检索结果导出为适用于 Zotero 的 BibTeX 文件。

## 集成方式对比

| 集成接口 | 适用场景 |
| --- | --- |
| **Agent Skill** | Agent 具备本地命令执行权限，需要引导完成安装诊断、数据源选型并直接调用 `paperseek` CLI |
| [MCP 服务](mcp.md) | 客户端不直接执行终端命令，通过标准 MCP 结构化工具协议调用检索与导出能力 |
| [HTTP API](api.md) | 自行开发前端应用、内部看板或后端服务对接 `/api/v1` 接口 |
