# MCP

将 PaperSeek 接入 Claude Desktop、Cursor、VS Code、Windsurf 等支持 **Model Context Protocol（MCP）** 的客户端，让 AI 助手通过结构化工具直接检索学术数据库、跟进进度、读取文献与引用图谱，并导出 BibTeX / RIS / CSV / JSON。

## 1. 安装 `paperseek-mcp`

在 **Python 3.12+** 环境中安装 `paperseek-mcp`（会自动安装同版本的 `"paperseek==1.0.0"`）：

```sh
python -m pip install "paperseek-mcp==1.0.0"
```

## 2. 配置客户端（推荐 `stdio` 模式）

在客户端的 MCP 配置文件中添加 `paperseek`。由于 `paperseek-mcp` 作为独立子进程运行，请在配置块的 `env` 字段中传入大模型与可选数据源环境变量：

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
        "PAPERSEEK_OPENALEX_API_KEY": "可选的OpenAlex免费密钥"
      }
    }
  }
}
```

- **虚拟环境可执行路径建议：** 桌面客户端通常不会自动加载你终端里的虚拟环境 `PATH`，建议在 `"command"` 中直接写可执行文件的**绝对路径**——例如 macOS/Linux 填 `"/Users/你的用户名/.local/share/paperseek/venv/bin/paperseek-mcp"`，Windows 填 `"C:/Users/你的用户名/AppData/Local/PaperSeek/venv/Scripts/paperseek-mcp.exe"`。
- **连接前快速自检：** 可在同一环境下先跑一次 `paperseek doctor --json` 确认变量无误。*（注：你在网页端 **设置 → 通用 → 网络代理** 中保存过的代理配置，MCP 进程会自动通过本地数据库读取复用。）*
- **保管好配置文件：** 含真实密钥的客户端配置文件仅留在本地，切勿提交到公开代码库。

## 3. 提供的 9 个 MCP 工具

| 工具名称 | 功能说明 |
| --- | --- |
| `list_sources` | 列出全部 11 个学术数据源及当前可用状态 |
| `get_source_capabilities` | 查询指定数据源支持的学科分类 ID、引用扩展能力与专用选项 |
| `start_search` | 提交持久化检索任务（`question`、`source`、`search_budget`），立即返回 `run_id` |
| `get_search_status` | 查询任务当前阶段与状态（`queued`、`running`、`completed`、`completed_with_warnings`、`failed`、`cancelled`） |
| `get_search_events` | 分页读取检索详细事件（每页 `1–200` 条） |
| `get_search_results` | 分页读取排序后的文献卡片与元数据（每页 `1–200` 条，跟随 `next_cursor` 直至为 `null`） |
| `get_citation_graph` | 读取 OpenAlex 引用扩展图谱的节点与引用边 |
| `cancel_search` | 请求取消排队中或正在运行的检索 |
| `export_results` | 将完整结果导出为 `json`、`csv`、`bibtex` 或 `ris` |

### 标准调用顺序

1. 调用 `list_sources`（需要学科筛选时再调 `get_source_capabilities`）确认数据源与分类 ID。
2. 调用 `start_search` 传入研究问题、数据源和预算（`fast`、`medium`、`high` 或 `max`），保存返回的 `run_id`。
3. 每隔几秒轮询一次 `get_search_status`，直到状态进入终态（`completed`、`completed_with_warnings`、`failed` 或 `cancelled`）。
4. 调用 `get_search_results` 按 `next_cursor` 游标分页读取文献，或直接调用 `export_results` 获取完整的 BibTeX / RIS / CSV / JSON。

检索记录默认保存在 `~/.paperseek/paperseek.db`（可通过 `--database` 或 `PAPERSEEK_DATABASE` 修改），因此在 MCP 中跑完的任务打开网页端也能直接查看。任务执行期间请保持 MCP 进程运行；客户端断开会话不会自动取消正在跑的任务（如需停止请显式调用 `cancel_search`）。

## 4. 使用本地或私有 Streamable HTTP（可选）

如果客户端需要通过 HTTP 连接 MCP 服务：

```sh
paperseek-mcp --transport streamable-http --host 127.0.0.1 --port 8766 --path /mcp
```

*（尚未适配 Streamable HTTP 的老版本客户端可改用 `--transport sse-legacy`。）*

- **空闲会话超时：** Streamable HTTP 会话闲置满 30 分钟后会自动关闭（旧会话 ID 返回 `404`，客户端重新握手建连即可）；后台检索任务不受影响，继续用原 `run_id` 查询即可。
- **非回环私有部署安全要求：** 若需监听非 `127.0.0.1` 地址，必须配置预共享令牌 `PAPERSEEK_MCP_SERVICE_TOKEN`（客户端每次请求携带 `Authorization: Bearer <token>`）、由反向代理提供 TLS 的 HTTPS 地址 `PAPERSEEK_MCP_PUBLIC_URL`，以及明确的 `PAPERSEEK_MCP_ALLOWED_HOSTS` 与 `PAPERSEEK_MCP_ALLOWED_ORIGINS` 白名单。同一实例下的所有客户端共用同一数据库和模型密钥，仅适用于个人或可信团队私有环境。

## 常见问题排查

- **客户端启动 MCP 服务失败：** 将 `"command"` 换成虚拟环境内 `paperseek-mcp` 的绝对路径，并查看客户端收集的 `stderr` 错误日志（`stdio` 模式下 `stdout` 专用于传输 MCP 协议消息）。
- **提示缺少模型配置：** 检查客户端配置的 `"env"` 对象中是否完整填写了 `PAPERSEEK_LLM_API_TYPE`、`PAPERSEEK_LLM_BASE_URL`、`PAPERSEEK_LLM_MODEL` 和 `PAPERSEEK_LLM_API_KEY`。
- **Agent 本身就能跑终端命令？** 也可以直接使用无需启动 MCP 服务的 [Agent Skill](skill.md)。
