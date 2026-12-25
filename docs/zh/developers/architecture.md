# 内部架构与模块索引

本页列出工作区各模块在 `backend/src/` 与 `web/src/` 中的代码位置与设计约束，供维护与开发参考。

- 在线版直接依赖社区版 Python 包与 `web/` 前端源码——共享的检索算法、计量统计与页面组件统一在本仓库维护，不在部署适配层重复实现。
- CSS 设计变量、基础控件类名与布局规范参见[界面规范](design-system.md)。

## 依赖方向与执行流程

- `paperseek_core` 负责检索、排序和核验算法。检索计划由 `query_compiler.py` 编译到各个数据源，`workflow/research.py` 协调检索、排序与元数据补全。
- `paperseek_app` 定义任务提交、执行和存储接口。`paperseek_community` 装配 SQLite、数据源、模型与 HTTP 路由。在线版复用任务接口，并通过 `ActiveRunExists` 向共享界面报告正在运行的检索。
- 文献核验的前端入口位于 `web/src/features/verification/`。`paperseek_app/verification.py` 处理导入和请求限制，`paperseek_community/api_routes/verification.py` 注入数据源与模型，`paperseek_core/verification/` 解析引文、查询候选并比较字段。
- `backend/tests/import_boundaries.py` 检查跨层依赖、直接数据库访问和模块顶层的循环导入。MCP 通过 `integrations/mcp/src/paperseek_mcp/application.py` 装配社区版应用。

## 源码模块定位表

*（下表中 Python 路径相对于 `backend/src/`，前端路径相对于仓库根目录。）*

| 功能职责 | 代码路径 |
| --- | --- |
| 精简候选集元数据与文献唯一标识 | `paperseek_core/bibliometrics/corpus.py` |
| 文献计量分布统计与字段覆盖率 | `paperseek_core/bibliometrics/statistics.py` |
| 关键词共现与文献耦合稀疏网络计算 | `paperseek_core/bibliometrics/networks.py` |
| 计量分析的创建、读取、导出与删除服务 | `paperseek_app/bibliometrics/services.py` |
| 计量存储端口契约与轻量记录模型 | `paperseek_app/bibliometrics/ports.py`、`paperseek_app/bibliometrics/models.py` |
| 社区版 SQLite 持久化与 FastAPI 路由 | `paperseek_community/persistence/sqlite_bibliometrics.py`、`paperseek_community/api_routes/bibliometrics.py` |
| 期刊分区匹配（ShowJCR / 北大核心 / CSSCI）与会议录用 | `paperseek_core/journal_metrics.py`、`paperseek_core/acceptance.py`、`paperseek_core/sources/openreview.py` |
| 检索参考附件本地解析与第 1 阶段意图注入 | `paperseek_core/attachments.py`、`paperseek_app/attachments.py`、`paperseek_community/api_routes/run_lifecycle.py` |
| 引文解析、多源/联网核验与 BibTeX/CSV/JSON 导出 | `paperseek_core/verification/`、`paperseek_app/verification.py`、`paperseek_community/persistence/sqlite_verification.py`、`paperseek_community/api_routes/verification.py` |
| 共享设置模型校验与连通性探测 | `paperseek_app/settings.py`、`paperseek_app/settings_probes.py` |
| 综述结构化 JSON 解析与格式修复 | `paperseek_core/review/structured.py` |
| 综述摘要证据抽取与章节大纲规划 | `paperseek_core/review/planning.py` |
| 综述分节生成、证据核对与共用提示词 | `paperseek_core/review/generation.py`、`paperseek_core/review/prompts.py` |
| 工作区外壳、侧栏导航与模块历史 | `web/src/features/workspace/` |
| 检索表单、实时四阶段面板与模型连接弹窗 | `web/src/features/search/`、`web/src/features/settings/ConnectionSheet.vue` |
| 文献计量视图、网络参数面板与浏览器布局 Worker | `web/src/features/bibliometrics/` |
| 文献核验导入预览、三色状态筛选与 BibTeX 导出 | `web/src/features/verification/` |
| 综述工作区、大纲编辑器与引文证据面板 | `web/src/features/review/` |

## 核心实现约束

- **候选集与评分结果分离**：检索阶段在多通道融合及截取模型评分预算之前保留已获取分页的文献精简元数据，并在任务完成时单独写入 `bibliometric_corpus` 产物（不放入 SSE 事件流或常规分页结果响应中）。
- **计量快照存储与删除一致性**：创建分析时将精简候选集与概览数据复制为独立压缩文件，SQLite 仅保存摘要信息与网络缓存索引。详情查询仅加载轻量概览，网络生成与 CSV/JSON 导出按需读取候选集。删除流程先标记数据库记录、再移除磁盘文件，并保留最小幂等删除标记，以防止延迟重试请求重新创建已删除记录。
- **网络计算规模控制**：节点/边上限及稀疏配对计算上限在 `paperseek_core` 内强制执行，高开销接口设有并发保护，力导向坐标计算运行于浏览器 Web Worker 中。禁止将重型统计逻辑置于历史列表查询或组件挂载生命周期中。
- **凭据加密与参数快照不可变性**：历史记录的显示标题独立于原始问题与运行参数快照存储。设置页保存的模型连接、数据源密钥与代理地址由 `paperseek_community/workspace_settings.py` 在磁盘加密，`web/src/features/settings/store.ts` 仅缓存脱敏元数据；已提交任务持有独立的临时加密凭据副本，重新打开历史任务时始终保留原始执行参数。

## 前端工作区组件分工

- **外壳与导航**：`WorkspaceShell.vue` 负责顶部栏、288px 可折叠侧栏、窄屏抽屉与主滚动容器；`Sidebar.vue` 负责四大模块导航与当前模块历史；`WorkspaceSettingsMenu.vue` 负责左下角设置与账户菜单。
- **设置页面**：`WorkspacePreferences.vue` 负责路由 `/settings/general`、`/settings/models` 与 `/settings/sources`（旧地址 `/settings/user` 跳转至通用设置），分别由 `SettingsModels.vue`、`ConnectionSheet.vue`、`SettingsSources.vue`、`NetworkProxy.vue`、`JournalTables.vue`、`OpenAccessLinks.vue` 和 `SettingsUser.vue` 实现。
  - 模型连接弹窗中的“测试连接”在内存中直接测试草稿而不写入存储；数据源配置弹窗中的“测试连接”先调用 `saveSource(false)` 保存密钥与选项后再执行测试。

## 回归验证命令

修改上述模块后，请执行 `test_bibliometrics.py`、`test_search_attachments.py`、`test_verification*.py`、任务恢复与导入边界检查、`npm --prefix web run typecheck`，以及 `web/tests/browser/` 下的 `shell.spec.ts`、`settings.spec.ts`、`records.spec.ts`、`verification.spec.ts` 与 `reviews.spec.ts`。评估 3,000～10,000 篇合成文献规模下的计量计算开销可运行 `backend/scripts/benchmark_bibliometrics.py`。
