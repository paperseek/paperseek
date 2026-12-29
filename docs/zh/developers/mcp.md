# MCP

将 PaperSeek 接入 Claude Desktop、Cursor、VS Code、Windsurf 等支持 **Model Context Protocol（MCP）** 的客户端，提供数据源查询、持久化检索提交、结果与引用图谱读取以及题录导出等结构化工具。

## 1. 安装 `paperseek-mcp`

在 **Python 3.12+** 环境中安装 `paperseek-mcp`（会自动安装版本一致的 `"paperseek==1.2.0rc2"`）：

```sh
python -m pip install "paperseek-mcp==1.2.0rc2"
```

## 2. 配置客户端（推荐 `stdio` 模式）

在客户端的 MCP 配置文件中添加 `paperseek`。由于 `paperseek-mcp` 作为独立子进程运行，需在 `env` 字段中传入模型与可选数据源环境变量：

```json
{
  "mcpServers": {
    "paperseek": {
      "command": "paperseek-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "PAPERSEEK_LLM_API_TYPE": "openai_chat",
        "PAPERSEEK_LLM_BASE_URL": "https://api.deepseek.com",
        "PAPERSEEK_LLM_MODEL": "deepseek-chat",
        "PAPERSEEK_LLM_API_KEY": "你的模型API密钥",
        "PAPERSEEK_OPENALEX_API_KEY": "可选的OpenAlex密钥"
      }
    }
  }
}
```

- **虚拟环境可执行文件路径**：桌面客户端通常不继承终端激活的虚拟环境 `PATH`，建议在 `"command"` 中填写可执行文件的**绝对路径**——例如 macOS/Linux 为 `"/Users/username/.local/share/paperseek/venv/bin/paperseek-mcp"`，Windows 为 `"C:/Users/username/AppData/Local/PaperSeek/venv/Scripts/paperseek-mcp.exe"`。
- **配置预检**：连接前可在相同环境下执行 `paperseek doctor --json` 验证配置。*（在 Web 界面 **设置 → 通用设置 → 网络代理** 中保存的代理设置，会通过本地数据库自动供 MCP 进程复用。）*
- **密钥保护**：包含真实 API 密钥的客户端配置文件仅限本地保存，切勿提交至代码仓库。

## 3. 可用工具列表

| 工具名称 | 说明 |
| --- | --- |
| `list_sources` | 列出全部 12 个学术数据源及其当前可用状态 |
| `get_source_capabilities` | 查询指定数据源支持的学科分类 ID、引用扩展能力与专用选项 |
| `start_search` | 提交持久化检索任务（`question`、`source`、`search_budget`），立即返回 `run_id` |
| `get_search_status` | 查询任务当前阶段与状态（`queued`、`running`、`completed`、`completed_with_warnings`、`failed`、`cancelled`） |
| `get_search_events` | 分页读取任务执行事件（每页 `1–200` 条） |
| `get_search_results` | 分页读取排序后的文献与元数据（每页 `1–200` 条，跟随 `next_cursor` 直至为 `null`） |
| `get_citation_graph` | 获取 OpenAlex 引用图谱节点与边 |
| `cancel_search` | 请求取消排队中或执行中的检索任务 |
| `export_results` | 导出全量结果，支持 `json`、`csv`、`bibtex`、`ris` 格式 |

### 标准调用流程

1. 调用 `list_sources`（如需按学科过滤可再调用 `get_source_capabilities`）确认数据源与分类 ID。
2. 调用 `start_search` 传入研究问题、数据源与预算（`fast`、`medium`、`high` 或 `max`），保存返回的 `run_id`。
3. 轮询 `get_search_status` 直至任务进入终态（`completed`、`completed_with_warnings`、`failed` 或 `cancelled`）。
4. 调用 `get_search_results` 按 `next_cursor` 游标分页读取结果，或调用 `export_results` 导出完整 BibTeX、RIS、CSV 或 JSON。

检索记录默认保存在 `~/.paperseek/paperseek.db`（可通过 `--database` 或 `PAPERSEEK_DATABASE` 修改），通过 MCP 提交的任务也可在 Web 界面中直接打开。任务执行期间需保持 MCP 进程运行；客户端断开会话不会自动取消任务，停止任务需调用 `cancel_search`。

## 4. Streamable HTTP 模式（可选） {#streamable-http}

如需通过本地或私有 HTTP 连接 MCP 服务：

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
```

*（尚未支持 Streamable HTTP 的旧版客户端可使用 `--transport sse-legacy`。）*

- **空闲会话超时**：Streamable HTTP 会话空闲满 30 分钟后自动关闭（原会话 ID 返回 HTTP `404`，客户端重新建立会话即可）；已提交的检索任务不受影响，继续使用原 `run_id` 查询即可。
- **非回环私有部署要求**：监听非 `127.0.0.1` 地址时，必须配置服务访问令牌 `PAPERSEEK_MCP_SERVICE_TOKEN`（客户端每次请求需携带 `Authorization: Bearer <token>`）、由反向代理终止 TLS 的 HTTPS 地址 `PAPERSEEK_MCP_PUBLIC_URL`，以及 `PAPERSEEK_MCP_ALLOWED_HOSTS` 与 `PAPERSEEK_MCP_ALLOWED_ORIGINS` 白名单。同一实例下的客户端共享同一数据库与模型凭据，仅适用于个人或私有可信环境。

## 故障排查

- **客户端启动 MCP 服务失败**：将 `"command"` 替换为虚拟环境内 `paperseek-mcp` 的绝对路径，并查看客户端 `stderr` 日志（`stdio` 模式下 `stdout` 专用于 MCP 协议消息传输）。
- **提示缺少模型配置**：确认客户端配置 `env` 中已完整设置 `PAPERSEEK_LLM_API_TYPE`、`PAPERSEEK_LLM_BASE_URL`、`PAPERSEEK_LLM_MODEL` 与 `PAPERSEEK_LLM_API_KEY`。
- **使用支持本地终端的 Agent**：可直接配置 [Agent Skill](skill.md) 通过 `paperseek` CLI 调用，无需运行 MCP 服务。
