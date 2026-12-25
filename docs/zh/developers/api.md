# HTTP API

启动 `paperseek serve` 后，服务端在 `/api/v1` 路径下提供版本化 REST 与 Server-Sent Events（SSE）接口。访问运行实例的 `http://127.0.0.1:8765/openapi.json` 可获取完整的请求与响应 Schema 定义。

## 1. 提交检索任务

在服务端已完成模型连接配置（通过 Web **设置 → 模型服务** 保存，或设置了 `PAPERSEEK_LLM_*` 环境变量）后，向 `/api/v1/runs` 发送 `POST` 请求：

```sh
curl -X POST http://127.0.0.1:8765/api/v1/runs \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: search-2026-001" \
  -d '{
    "question": "不同资金支持机制如何影响开源软件的长期维护？",
    "source": "openalex",
    "search_budget": "fast"
  }'
```

接口返回 **HTTP 202 Accepted** 及任务快照 JSON，请记录其中的 `id`（即 `run_id`）。

- **幂等键（`Idempotency-Key`）**：每次新建检索任务应使用新的幂等键；仅在因网络超时重试同一次提交请求时复用相同的幂等键与请求体，以防重复创建任务。
- **可选参考附件解析（`POST /api/v1/runs/attachment`）**：向 `/api/v1/runs/attachment?filename=proposal.pdf` 发送原始文件字节（`Content-Type: application/octet-stream`，上限 10 MiB），可提取结构化参考摘要（返回 `AttachmentPreview`，含 `filename`、`format`、`text`、`char_count`、`page_count`、`total_pages` 与 `truncated`）。将返回的 `text` 与 `filename` 作为可选字段 `reference_context`、`reference_filename` 一并传入 `POST /api/v1/runs`，即可作为第 1 阶段检索意图识别的背景参考。

## 2. 查询状态、分页读取与导出

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/v1/runs/{run_id}` | 获取任务状态快照（`queued`、`running`、`cancelling`、`completed`、`completed_with_warnings`、`failed`、`cancelled`） |
| `GET` | `/api/v1/runs/{run_id}/events` | 订阅 SSE 阶段与批处理实时事件流 |
| `POST` | `/api/v1/runs/{run_id}/cancel` | 请求取消排队中或执行中的任务 |
| `GET` | `/api/v1/runs/{run_id}/results` | 分页与条件过滤结果（支持 `query`、`min_score`、`metadata`、`journal`、`acceptance`、`sort`、`cursor`） |
| `GET` | `/api/v1/runs/{run_id}/citation-map` | 获取 OpenAlex 引用图谱节点与边 |
| `GET` | `/api/v1/runs/{run_id}/export?format=bibtex` | 导出全量结果，格式支持 `csv`、`json`、`bibtex`、`ris` |
| `GET` | `/api/v1/history` | 分页读取历史检索记录 |

已选文献导出、运行审计信息、文献计量分析与网络生成、综述项目及生成任务等接口均包含在 `/openapi.json` 定义中。

### 示例：查询完成状态并导出 BibTeX

```sh
# 轮询任务状态直至 completed 或 completed_with_warnings
curl http://127.0.0.1:8765/api/v1/runs/<run_id>

# 下载完整 BibTeX 题录文件
curl -OJ "http://127.0.0.1:8765/api/v1/runs/<run_id>/export?format=bibtex"
```

## 3. 文献核验 {#verification}

先预览，再将返回的 `references` 中每条引文分别提交核验。以下示例需要 curl 和 jq。

```sh
base=http://127.0.0.1:8765/api/v1/verification
curl -fsS "$base/preview?format=txt&style=auto" \
  -H "Content-Type: application/octet-stream" --data-binary "PMID:26017442" |
  jq '{reference: .references[0], use_model: false}' |
  curl -fsS "$base/check" -H "Content-Type: application/json" --data-binary @-
```

- `POST /api/v1/verification/preview` 接收原始文件或文本字节，最多 5 MiB、500 条。查询参数 `format` 可用 `txt`、`bib`、`bibtex`、`ris`、`csv`、`tsv`、`xlsx`。可选 `style` 支持 `auto`、`apa`、`mla`、`chicago`、`gb`、`vancouver`、`ama`。工作表 `sheet` 和引文列 `column` 从 0 编号，默认第一个工作表、自动识别列（`-1`）。
- 要保存进度，向 `POST /api/v1/verification/history` 提交 `references` 与 `use_model`。逐条核验时，将返回的 `id` 作为 `record_id` 传入，并保持行号、原始引文及模型辅助开关一致。省略该参数可单独核验，不保存记录。
- 使用 `GET /api/v1/verification/history?query=&offset=0` 查询记录。对 `/api/v1/verification/history/{id}` 使用 `GET`、`PATCH`（提交 `title`）或 `DELETE` 可分别读取、重命名或删除记录。
- 将 `references`、`use_model`、`use_web` 提交给 `POST /api/v1/verification/jobs`，返回 202 和批次 ID 后由服务端运行。通过历史详情的 `progress` 查看进度，用 `POST /api/v1/verification/history/{id}/pause` 暂停。继续时向 jobs 提交同一批次和 `record_id`，可选 `retry: true` 以重试证据不足项。
- `POST /api/v1/verification/check` 接收单条 `reference` 和可选的 `use_model`（默认 `false`），返回 `verdict`、`checks`、`issues`、`candidates` 及各字段比对。详见[文献核验](../guide/verification.md)。
- 已保存批次可调用 `POST /api/v1/verification/history/{id}/assist` 开启辅助，此后核验请求需传 `use_model: true`。
- 对已保存结果联网补查时，使用相同的 `record_id` 和引文再次提交核验，并传 `supplement: true`。服务端使用已保存的证据和设置中的 Search 连接。完成后 `web` 字段返回服务商、时间及来源链接。重复请求会复用已保存的联网结果。若返回 HTTP 503，原核验结果仍保留。
  `parsing_model` 和 `wording_model` 分别记录引文解析和作者或出处比对的 AI 状态，值为 `off`、`unavailable`、`assisted` 或 `fallback`。`model` 汇总两步的状态。每个候选的 `assisted` 列出由 AI 确认一致的字段。
  单条核验限时 35 秒，其中引文解析和字段比对共用 15 秒的 AI 调用时间。达到核验时限的查询在 `checks` 中标为 `budget_exhausted`。直接查询未确认 DOI 时，会继续按题名查找带有该 DOI 的记录。
- HTTP 413 表示上传超限，422 表示导入内容或字段需要修正。

## 客户端实现建议

- **SSE 断线恢复**：`/events` 仅作为持久化任务的实时进度传输通道；连接中断时应先调用 `GET /api/v1/runs/{run_id}` 同步当前状态，再按已接收的事件序号重连 `/events`，无需重新提交检索。
- **游标分页读取**：`/results` 采用游标分页，需循环请求 `next_cursor` 直至返回 `null`（如需直接获取全量结果，可调用 `/export?format=json`）。
- **主机名与同源策略**：`curl`、Python `httpx` 等非浏览器客户端可直接访问 `http://127.0.0.1:8765/api/v1/...`；通过浏览器前端或反向代理域名访问时，请按[网络访问与反向代理](../self-hosting/index.md#network-access)配置 `PAPERSEEK_ALLOWED_HOSTS`。
- **文本安全渲染**：客户端展示文献元数据与模型生成文本时，应按纯文本转义渲染，不将其作为可执行 HTML 解析。
