# 贡献指南

欢迎提交文档修订、数据源适配修复、可复现的 Bug 报告与聚焦的功能改进。涉及交互流程或核心行为的较大变更，建议先通过 Issue 沟通设计方案再进入编码实现。

## 代码仓库目录职责

| 路径 | 职责范围 |
| --- | --- |
| `backend/src/paperseek_core` | 检索式迭代、多路召回、数据源客户端、初排序与语言模型评分、综述生成与模型协议 |
| `backend/src/paperseek_app` | 任务提交、租约执行、取消、恢复、连通性探测与持久化端口抽象 |
| `backend/src/paperseek_community` | SQLite 存储实现、本地文件产物、凭据加密、FastAPI `/api/v1` 服务与 CLI |
| `web` | 社区版与在线版共用的 Vue 3 + TypeScript 前端工作区 |
| `integrations/mcp` | 独立发布的 `paperseek-mcp` 协议适配包 |
| `integrations/skills` | PaperSeek Agent Skill（`SKILL.md` 与 `references/`） |
| `docs` | 中英文 VitePress 文档站（英文位于 `docs/`，中文对应目录为 `docs/zh/`） |

在线版直接复用社区版的 Python 包与 `web/` 前端源码，共享行为修复与界面更新统一在本仓库完成。

## 架构设计 {#architecture}

PaperSeek `1.0` 采用**模块化单体与持久化任务执行器**架构，将检索算法、任务编排与本地存储分层解耦，同时打包为单命令可启动的本地发行包。

### 分层依赖边界

- **`paperseek_core`**：实现查询拆解、多路召回、候选融合、引用扩展、排序、综述生成及 HTTP 客户端（基于 `Pydantic` 与 `httpx`，不依赖 FastAPI、账户认证或 SQLite）。
- **`paperseek_app`**：负责任务提交、Worker 租约、取消、检查点与数据查询，通过显式端口（Ports）访问底层存储。
- **`paperseek_community`**：提供 SQLite 存储（Alembic 版本迁移）、本地产物目录、AES-GCM 凭据加密、FastAPI 路由及六命令 CLI。发布的 `paperseek` wheel 同时包含以上三个 Python 包及预构建前端静态资源。
- **`paperseek-mcp`**：独立安装且版本严格一致（`"paperseek==1.0.0"`）的 MCP 协议层，直接调用 `paperseek_app` 服务。

### 持久化任务生命周期

1. 提交检索时，应用层记录当次生效的参数快照并在数据库中创建任务记录。
2. Worker 通过租约（Lease）认领任务并执行异步工作流，按事务提交有序事件、检查点（Checkpoint）与产物引用；全部必需数据写入存储后，任务状态更新为完成。
3. 前端加载任务快照，并通过 SSE（`/api/v1/runs/{run_id}/events`）订阅增量事件。任务中断后，社区版支持从已提交的兼容检查点恢复执行；租约与取消校验阻止失效 Worker 提交延迟结果。

社区版使用本地 SQLite 与磁盘文件存储；在线版在适配层提供 PostgreSQL、对象存储、账户隔离与积分结算，不侵入检索算法层。各模块的源码文件索引参见[内部架构](architecture.md)。

### 前后端契约同步

`web/` 前端对接 `/api/v1` 接口，TypeScript 接口类型定义与模型服务商预设通过 `backend/scripts/generate_openapi_types.py` 自动生成。修改后端接口 Schema 或模型预设时需同步重新生成。

## 本地开发环境配置

环境要求：**Python 3.12+**、**`uv`** 与 **Node.js 22+ / npm**：

```sh
uv sync --locked --project backend
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run build -- --outDir ../backend/src/paperseek_community/static --emptyOutDir
uv run --locked --project backend paperseek serve
```

进行前端热更新开发时，保持后端 `paperseek serve` 运行在默认端口 `8765`，在另一终端执行 `npm --prefix web run dev`（Vite 会将 `/api` 请求代理至 `http://127.0.0.1:8765`）。

## 代码质量与测试验证

```sh
uv run --directory backend --locked ruff check --config pyproject.toml src ../integrations/mcp/src
uv run --directory backend --locked mypy
uv run --directory backend --locked python tests/import_boundaries.py
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py"
uv run --directory backend --locked python scripts/generate_openapi_types.py --check
npm --prefix web run typecheck
npm --prefix web run build
```

- **静态检查与类型校验**：`ruff` 检查 `backend/src` 与 `integrations/mcp/src`；`mypy` 检查 `backend/pyproject.toml` 列出的共享传输、多密钥轮询、凭据与设置模块；前端执行严格模式 TypeScript 类型检查。
- **测试隔离原则**：连接真实第三方 API 的实验须与确定性自动化测试分离，禁止使用真实用户数据库执行迁移或集成测试。

### 测试范围与维护 {#测试范围与维护}

在能够捕获缺陷的最低层级编写回归测试，优先扩展负责该行为的既有测试模块，不在 Web、CLI、MCP 多层重复验证同一业务流程：

| 层次边界 | 主要测试套件 |
| --- | --- |
| 检索式规划、数据源 HTTP 映射、排序、综述证据核对 | 使用受控夹具的后端行为测试（`backend/tests/behavior/test_*.py`） |
| SQLite 事务、版本迁移、租约、取消与恢复 | 持久化、生命周期与迁移测试（`tests/behavior/test_run_*`、`tests/migration/`） |
| 工作区导航、表单交互、移动端抽屉与无障碍 | Playwright 浏览器测试（`web/tests/browser/*.spec.ts`） |
| 安装包分发、CLI 启动与 MCP 传输协议 | 独立安装冒烟测试与干净 Docker 镜像构建（`.github/workflows/ci.yml`） |

`backend/tests/behavior/` 功能测试归属：

| 功能模块 | 对应测试文件 |
| --- | --- |
| 任务提交、默认配置与检索式语法 | `test_submission.py`、`test_query_syntax.py`（API / CLI / MCP 仅验证参数转发与错误码映射） |
| 召回、数据源与排序 | `test_query_*`、`test_search_*`、`test_candidate_selection.py`、`test_ranking.py`、`test_source_http.py`、`test_model_http.py`、`test_http_retry.py` |
| 综述证据与正文生成 | `test_review_evidence.py`、`test_review_planning.py`、`test_review_generation.py`、`test_review_selection.py`、`test_review_output.py` |
| 综述持久化与接口 | `test_review_storage.py`、`test_review_api.py` |
| 任务执行、结果与计量 | `test_run_*`、`test_worker.py`、`test_results.py`、`test_bibliometrics.py` |

测试断言应针对影响用户的核心行为（请求映射、排序结果、访问权限与主机校验、数据完整性），避免绑定界面具体文案或私有函数名。开发期间可先执行目标测试模块：

```sh
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_review*.py" -v -b
uv run --directory backend --locked python -m unittest discover -s tests/behavior -p "test_*.py" -k cancel -v -b
npm --prefix web run test:browser -- reviews.spec.ts
```

## 文档站构建与检查

```sh
npm ci
npm run docs:dev
npm run docs:check
npm run docs:lint
npm run docs:build
```

运行文档首页滚动与右侧目录跳转测试：

```sh
cd web
npx playwright test --config playwright.docs.config.ts scrolling.spec.ts
```

- **中英文文件对等**：英文页面位于 `docs/`，中文页面逐文件对应于 `docs/zh/`。`npm run docs:check` 会校验双语文件对等、重定向占位页与固定版本号（`1.0.0`）。
- **编写约定**：
  - 标题以操作任务为导向，采用简洁规范的技术文档表述，优先提供可直接复制执行的命令与配置示例（macOS/Linux 与 Windows PowerShell 语法不同时使用 `code-group` 并列展示）。
  - 界面按钮、菜单与标签名称与 `web/src/locales/ui.ts` 保持一致（如社区版为 **设置 → 模型 API**，在线版为 **设置 → 模型服务**；检索预算为 **自动 / 快速 / 均衡 / 深入 / 全面**）。
  - 在对应功能页面注明数据与方法边界（例如文献计量统计当次检索获取的去重候选集，综述基于论文摘要合成、正式引用前需核对原文全文）。
- **已发布路径兼容**：移动或合并已发布页面时，须在原路径保留 `noindex` 跳转占位页（参见 `docs/zh/user-manual.md`）。VitePress 构建时会对失效内部链接或锚点报错。

## 提交 Pull Request

提交 PR 时请说明解决的问题、受影响的功能范围及已执行的验证命令（涉及界面变更请附修改前后截图）。所有贡献均须遵循[行为准则](https://github.com/paperseek/paperseek/blob/main/CODE_OF_CONDUCT.md)并兼容 [Apache-2.0](https://github.com/paperseek/paperseek/blob/main/LICENSE) 许可证。
