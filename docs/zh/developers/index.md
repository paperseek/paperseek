# 开发者与集成

将 PaperSeek 集成至终端脚本、AI Agent 工具链或自定义应用中，或参与项目代码与文档开发。

## 集成接口对比

以下四种接口底层共用 `paperseek_app` 应用服务与本地 SQLite 数据库（默认路径 `~/.paperseek/paperseek.db`），通过任一接口提交的检索记录均可在 Web 界面中查看：

| 集成接口 | 适用场景 |
| --- | --- |
| [命令行（CLI）](cli.md) | 在终端、批处理脚本或自动化任务中执行文献检索、配置诊断、服务管理与数据迁移 |
| [MCP 服务](mcp.md) | 为 Claude Desktop、Cursor、VS Code、Windsurf 等 MCP 客户端提供结构化文献检索与导出工具 |
| [Agent Skill](skill.md) | 引导具备本地终端执行能力的 Agent（Claude Code、Codex、Cursor、Antigravity 等）安装、诊断并调用本地 PaperSeek |
| [HTTP API](api.md) | 基于运行中的 `paperseek serve`（`/api/v1` 与 SSE）开发自定义前端或业务系统 |

## 参与贡献

- [贡献指南](contributing.md) — 代码目录职责、前后端开发环境、测试套件分工与文档规范。
- [内部架构](architecture.md) — 核心模块索引、文献计量快照存储机制与工作区状态说明。
- [界面规范](design-system.md) — CSS 设计变量、基础控件样式与响应式布局规则。
