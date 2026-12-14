# 开发者与集成

将 PaperSeek 接入你自己的终端脚本、AI Agent 助手或业务系统，或参与开源代码与文档贡献。

## 选择合适的集成方式

以下四种入口底层共用同一套 `paperseek_app` 服务和本地 SQLite 数据库（默认 `~/.paperseek/paperseek.db`），在任一入口跑完的检索都能在网页端直接打开：

| 集成入口 | 适用场景 |
| --- | --- |
| [命令行（CLI）](cli.md) | 在终端、批处理脚本或自动化流水线中直接执行检索、环境自检、启动服务或迁移数据 |
| [MCP 服务](mcp.md) | 让 Claude Desktop、Cursor、VS Code、Windsurf 等支持 MCP 的客户端通过结构化工具调用检索与导出 |
| [Agent Skill](skill.md) | 让支持执行本地命令的 Agent（Claude Code、Codex、Cursor、Antigravity 等）学会自动安装、检查并调用本地 PaperSeek |
| [HTTP API](api.md) | 基于运行中的 `paperseek serve`（`/api/v1` + SSE）二次开发自己的前端或内部应用 |

## 参与开源贡献

- [贡献指南](contributing.md) — 代码目录职责、本地前后端联调、测试套件分工与文档编写规范。
- [内部架构](architecture.md) — 核心模块文件索引、文献计量快照机制与工作区状态说明。
- [界面规范](design-system.md) — CSS 设计变量、基础组件样式与响应式布局约定。
