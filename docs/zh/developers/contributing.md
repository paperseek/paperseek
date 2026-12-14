# 贡献指南

欢迎参与文档润色、数据源适配改进、可复现 Bug 反馈和功能优化！如果是涉及交互流程或核心行为的较大改动，建议先提一个 Issue 沟通设计思路，再开始编码。

## 代码仓库目录职责

| 路径 | 职责范围 |
| --- | --- |
| `backend/src/paperseek_core` | 检索式迭代、多路召回、数据源客户端、初排序与大模型评分、综述生成与模型协议 |
| `backend/src/paperseek_app` | 任务提交、租约执行、取消、恢复、连通性探测与持久化端口抽象 |
| `backend/src/paperseek_community` | SQLite 存储实现、本地文件产物、密钥加密、FastAPI `/api/v1` 服务与 CLI |
| `web` | 社区版与在线版共用的 Vue 3 + TypeScript 前端界面 |
| `integrations/mcp` | 独立发布的 `paperseek-mcp` 协议适配包 |
| `integrations/skills` | PaperSeek Agent Skill（`SKILL.md` 与 `references/`） |
| `docs` | 中英文 VitePress 文档站（英文在 `docs/`，中文镜像在 `docs/zh/`） |

在线版直接复用社区版的 Python 包与 `web/` 前端代码，因此通用功能修复与界面改进统一在本仓库完成。

## 架构设计 {#architecture}

PaperSeek `1.0` 采用**模块化单体 + 持久化任务执行器**架构：在代码层面把检索算法、任务编排和本地存储解耦，而在分发层面打包成单条命令即可启动的本地应用。

### 分层依赖边界

- **`paperseek_core`：** 实现查询拆解、召回、候选融合、引用扩展、排序、综述起草及 HTTP 协议层（仅依赖 `Pydantic`、`httpx` 等基础库，不依赖 FastAPI、账号系统或 SQLite）。
- **`paperseek_app`：** 负责任务提交、Worker 租约、取消、检查点与数据查询，通过显式端口（Ports）调用底层存储。
- **`paperseek_community`：** 提供 SQLite 持久化（Alembic 迁移）、本地产物目录、AES-GCM 凭据加密、FastAPI 路由和六命令 CLI。发布的单个 `paperseek` wheel 同时包含以上三个 Python 包及预构建好的前端静态资源。
- **`paperseek-mcp`：** 独立安装、与主包严格同版本绑定（`"paperseek==1.0.0"`）的 MCP 协议层，直接复用 `paperseek_app` 服务。

### 持久化任务生命周期

1. 提交检索时，应用层固化当次生效的参数快照并在数据库中创建任务记录。
2. Worker 通过租约（Lease）认领任务并推进异步工作流，按事务写入有序事件、检查点（Checkpoint）和产物引用；所有必需产物落盘后任务才切换为完成态。
3. 前端先拉取任务快照，再通过 SSE（`/api/v1/runs/{run_id}/events`）订阅增量事件。任务意外中断时，社区版可从已提交的兼容检查点续跑；租约与取消状态校验可防止旧 Worker 写入过期结果。

社区版使用本地 SQLite 与磁盘目录存储；在线版则在适配层接入 PostgreSQL、对象存储、多租户隔离与积分结算，不侵入核心检索算法。各业务模块的源码文件索引见[内部架构](architecture.md)。

### 前后端契约同步

`web/` 前端围绕 `/api/v1` 构建，TypeScript 接口类型与模型服务商预设均由后端脚本 `backend/scripts/generate_openapi_types.py` 自动生成——修改后端接口字段或模型预设后请同步重新生成。

## 本地开发环境搭建

需要 **Python 3.12+**、**`uv`** 以及 **Node.js 22+ / npm**：

```sh
uv sync --locked --project backend
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run build -- --outDir ../backend/src/paperseek_community/static --emptyOutDir
uv run --locked --project backend paperseek serve
```

开发调试前端界面时，保持后端 `paperseek serve` 运行在默认的 `8765` 端口，另开一个终端执行 `npm --prefix web run dev` 即可热更新（Vite 会自动将 `/api` 代理至 `http://127.0.0.1:8765`）。

## 代码质量与测试检查

```sh
uv run --directory backend --locked ruff check --config pyproject.toml src ../integrations/mcp/src
uv run --directory backend --locked mypy
uv run --directory backend --locked python tests/import_boundaries.py
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py"
uv run --directory backend --locked python scripts/generate_openapi_types.py --check
npm --prefix web run typecheck
npm --prefix web run build
```

- **静态检查：** `ruff` 负责检查 `backend/src` 与 `integrations/mcp/src`；`mypy` 检查 `backend/pyproject.toml` 列出的共享传输、多 Key 轮询、凭据与配置模块；前端启用严格 TypeScript 类型检查。
- **测试隔离：** 调用真实第三方 API 的探索性实验请与自动化确定性测试分开，切勿拿真实用户数据库跑迁移或集成测试。

### 测试范围与维护 {#测试范围与维护}

回归测试应放在能捕获问题的最低一层，优先扩展该行为已有的测试模块，避免在 Web、CLI、MCP 三端重复跑同一套端到端流程：

| 层次边界 | 主要测试套件 |
| --- | --- |
| 检索式规划、数据源 HTTP 映射、排序、综述证据核对 | 使用受控夹具的后端行为测试（`backend/tests/behavior/test_*.py`） |
| SQLite 事务、版本迁移、租约、取消与恢复 | 持久化、生命周期与迁移测试（`tests/behavior/test_run_*`、`tests/migration/`） |
| 工作区导航、表单交互、移动端抽屉与无障碍 | Playwright 浏览器测试（`web/tests/browser/*.spec.ts`） |
| 打包分发、CLI 启动与 MCP 传输协议 | 独立安装冒烟测试与干净 Docker 镜像构建（`.github/workflows/ci.yml`） |

`backend/tests/behavior/` 功能测试归属表：

| 功能模块 | 对应测试文件 |
| --- | --- |
| 任务提交、默认配置与检索式语法 | `test_submission.py`、`test_query_syntax.py`（API / CLI / MCP 仅测参数转发与错误码映射） |
| 召回、数据源与排序 | `test_query_*`、`test_search_*`、`test_candidate_selection.py`、`test_ranking.py`、`test_source_http.py`、`test_model_http.py`、`test_http_retry.py` |
| 综述证据与正文生成 | `test_review_evidence.py`、`test_review_planning.py`、`test_review_generation.py`、`test_review_selection.py`、`test_review_output.py` |
| 综述持久化与接口 | `test_review_storage.py`、`test_review_api.py` |
| 任务执行、结果与计量 | `test_run_*`、`test_worker.py`、`test_results.py`、`test_bibliometrics.py` |

断言应聚焦对用户有实际意义的行为（请求参数映射、排序顺序、越权/主机名拦截、数据完整性），不要绑死界面展示文案或私有辅助函数名。日常开发可先只跑相关模块：

```sh
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_review*.py" -v -b
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py" -k cancel -v -b
npm --prefix web run test:browser -- reviews.spec.ts
```

## 编写与检查文档站

```sh
npm ci
npm run docs:dev
npm run docs:check
npm run docs:lint
npm run docs:build
```

如需运行文档首页翻页与右侧目录跳转测试：

```sh
cd web
npx playwright test --config playwright.docs.config.ts scrolling.spec.ts
```

- **中英文文件一一对应：** 英文文档位于 `docs/`，中文文档逐文件镜像在 `docs/zh/`。`npm run docs:check` 会自动校验双语文件对等、重定向占位页与版本号固定值（`1.0.0`）。
- **编写约定：**
  - 标题以具体操作为导向，正文简明直接，优先提供可直接复制的命令与配置示例（macOS/Linux 与 Windows PowerShell 语法不同时用 `code-group` 并列展示）。
  - 界面按钮、菜单和标签名称与 `web/src/locales/ui.ts` 保持一致（例如社区版为 **设置 → 模型 API**，在线版为 **设置 → 模型服务**；检索预算为 **自动 / 快速 / 均衡 / 深入 / 全面**）。
  - 在对应功能页说明数据与方法范围（例如文献计量统计当次检索抓回的去重候选池，综述基于论文摘要合成、正式引用前需核对原文全文）。
- **保持已发布 URL 可用：** 移动或合并旧页面时，请在原路径保留 `noindex` 跳转占位页（参考 `docs/zh/user-manual.md`）。VitePress 构建时遇到任何死链或失效锚点都会直接报错拦截。

## 提交 Pull Request

提交 PR 时请简要说明解决的问题、涉及的产品模块与本地跑过的检查命令（涉及界面改动的建议附上前后对比截图）。所有贡献均遵循[行为准则](https://github.com/paperseek/paperseek/blob/main/CODE_OF_CONDUCT.md)并以 [Apache-2.0](https://github.com/paperseek/paperseek/blob/main/LICENSE) 许可证发布。
