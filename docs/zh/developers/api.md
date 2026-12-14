# HTTP API

`paperseek serve` 启动后，会在 `/api/v1` 下提供版本化的 REST 与 Server-Sent Events（SSE）接口。直接访问本地服务的 `http://127.0.0.1:8765/openapi.json`，即可查看当前版本完整的接口路径、请求参数与响应 Schema。

## 1. 提交检索任务

在服务端已配置好模型连接（通过网页 **设置 → 模型 API** 保存，或启动前设置了 `PAPERSEEK_LLM_*` 环境变量）后，向 `/api/v1/runs` 发送 `POST` 请求：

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

服务端会返回 **HTTP 202 Accepted** 及当前任务快照，请保存返回 JSON 中的 `id`（即 `run_id`）。

- **幂等键（`Idempotency-Key`）：** 每次有意发起新检索时请生成新的幂等键；仅在因网络抖动重试同一次提交请求时复用原幂等键，防止创建重复任务。

## 2. 跟踪进度、分页读取与导出

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/v1/runs/{run_id}` | 读取任务状态快照（`queued`、`running`、`cancelling`、`completed`、`completed_with_warnings`、`failed`、`cancelled`） |
| `GET` | `/api/v1/runs/{run_id}/events` | 订阅 SSE 实时阶段与批处理事件流 |
| `POST` | `/api/v1/runs/{run_id}/cancel` | 请求取消排队中或运行中的任务 |
| `GET` | `/api/v1/runs/{run_id}/results` | 分页与筛选结果（支持 `query`、`min_score`、`metadata`、`journal`、`acceptance`、`sort`、`cursor` 等参数） |
| `GET` | `/api/v1/runs/{run_id}/citation-map` | 获取 OpenAlex 引用图谱节点与边 |
| `GET` | `/api/v1/runs/{run_id}/export?format=bibtex` | 下载完整结果文件，支持 `csv`、`json`、`bibtex`、`ris` |
| `GET` | `/api/v1/history` | 分页获取历史检索列表 |

此外，勾选子集导出、文献计量分析与网络生成、综述大纲与分节写作等全套接口定义均可直接在 `/openapi.json` 中查阅。

### 示例：查询完成状态并导出 BibTeX

```sh
# 轮询任务状态直至变为 completed 或 completed_with_warnings
curl http://127.0.0.1:8765/api/v1/runs/<run_id>

# 下载完整 BibTeX 题录文件
curl -OJ "http://127.0.0.1:8765/api/v1/runs/<run_id>/export?format=bibtex"
```

## 客户端对接注意事项

- **SSE 断线直接重连即可：** `/events` 只是持久化任务的实时进度通道；若长连接断开，先调 `GET /api/v1/runs/{run_id}` 同步最新状态，再按上次收到的事件序号重连 `/events` 即可，切勿重新 `POST /api/v1/runs`。
- **结果分页游标：** `/results` 采用游标分页，循环读取 `next_cursor` 直至为 `null`（若需一次性获取全量数据，直接调 `/export?format=json` 更省事）。
- **主机名与跨域校验：** `curl`、Python `httpx` 等服务端脚本直连 `http://127.0.0.1:8765/api/v1/...` 不受浏览器同源校验影响；若通过反向代理域名或浏览器端接入，请参考[局域网访问与反向代理配置](../self-hosting/index.md#network-access)配置 `PAPERSEEK_ALLOWED_HOSTS`。
- **安全渲染文本：** 文献元数据与模型输出文字请始终按纯文本转义渲染，不要直接当作原始 HTML 插入页面。
