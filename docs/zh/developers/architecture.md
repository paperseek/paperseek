# 内部架构与模块索引

本页梳理核心功能在 `backend/src/` 与 `web/src/` 中的代码落点与设计约束，方便参与开发的贡献者快速定位文件。

- 在线版直接依赖社区版的 Python 包与 `web/` 前端源码——共享的检索算法、计量逻辑和页面组件均在本仓库维护，不在部署适配层复制代码。
- CSS 设计变量、基础控件类名与布局规范见[界面规范](design-system.md)。

## 源码模块定位表

*（下表中 Python 路径相对于 `backend/src/`，前端路径相对于仓库根目录。）*

| 功能领域 | 源码位置 |
| --- | --- |
| 精简候选集元数据与文献去重标识 | `paperseek_core/bibliometrics/corpus.py` |
| 文献计量分布统计与字段覆盖率 | `paperseek_core/bibliometrics/statistics.py` |
| 关键词共现与文献耦合稀疏网络计算 | `paperseek_core/bibliometrics/networks.py` |
| 计量分析的创建、查询、导出与删除服务 | `paperseek_app/bibliometrics/services.py` |
| 计量存储端口契约与轻量记录模型 | `paperseek_app/bibliometrics/ports.py`、`models.py` |
| 社区版 SQLite 持久化与 FastAPI 路由 | `paperseek_community/persistence/sqlite_bibliometrics.py`、`api_routes/bibliometrics.py` |
| 期刊分区匹配（ShowJCR / 北大核心 / CSSCI）与顶会录用 | `paperseek_core/journal_metrics.py`、`paperseek_core/acceptance.py`、`paperseek_core/sources/openreview.py` |
| 共享设置模型校验与连通性探测 | `paperseek_app/settings.py`、`paperseek_app/settings_probes.py` |
| 综述结构化 JSON 解析与截断/格式自动修复 | `paperseek_core/review/structured.py` |
| 综述摘要证据抽取与章节大纲规划 | `paperseek_core/review/planning.py` |
| 综述分节起草、证据核对与共用提示词 | `paperseek_core/review/generation.py`、`paperseek_core/review/prompts.py` |
| 工作区外壳、侧栏导航与模块历史 | `web/src/features/workspace/` |
| 检索表单、实时四阶段面板与模型连接弹窗 | `web/src/features/search/`、`web/src/features/settings/ConnectionSheet.vue` |
| 文献计量视图、网络参数面板与浏览器布局 Worker | `web/src/features/bibliometrics/` |
| 综述工作区、大纲编辑器与引文证据面板 | `web/src/features/review/` |

## 核心实现约束

- **完整候选池与最终评分结果分离：** 检索阶段在多通道融合和截取大模型评分预算之前，会保留已拉取分页的文献精简元数据，并在任务完成时单独写出 `bibliometric_corpus` 产物（不塞进 SSE 事件流或常规分页结果接口，保持检索响应轻量）。
- **计量快照存储与安全删除：** 创建分析时将精简候选集和概览数据复制为独立压缩文件，SQLite 仅保存摘要信息与网络缓存索引。打开详情页时只读轻量概览，生成网络或导出 CSV/JSON 时才按需加载候选集。删除时先标记记录、再清理磁盘文件，并保留最小幂等墓碑记录，防止网络延迟重试使已删记录“复活”。
- **网络图计算边界：** 节点/边规模上限和稀疏配对计算上限在 `paperseek_core` 内强约束，高开销接口有并发保护，力导向坐标布局放在浏览器 Web Worker 中执行。切勿把重型统计逻辑放进历史列表查询或组件挂载钩子里。
- **密钥加密与历史不可变性：** 历史记录的显示标题与原始提问、运行参数快照分开存放。设置页保存的模型连接、数据源密钥和代理地址由 `paperseek_community/workspace_settings.py` 在磁盘加密，`web/src/features/settings/store.ts` 仅缓存脱敏元数据；已提交任务拥有独立的临时加密凭据副本，重新打开任何历史任务都不会被当前的全局默认设置覆盖。

## 前端工作区组件分工

- **外壳与导航：** `WorkspaceShell.vue` 管理顶部栏、288px 可完全折叠侧栏、窄屏抽屉和主滚动容器；`Sidebar.vue` 负责三大模块切换与当前模块历史；`WorkspaceSettingsMenu.vue` 负责左下角设置与账户菜单。
- **设置中心：** `WorkspacePreferences.vue` 路由 `/settings/models`、`/settings/sources`、`/settings/general` 和 `/settings/user`，由 `SettingsModels.vue`、`ConnectionSheet.vue`、`SettingsSources.vue`、`NetworkProxy.vue`、`JournalTables.vue`、`OpenAccessLinks.vue` 和 `SettingsUser.vue` 分别实现。
  - 模型连接弹窗中的“测试连接”在内存中直接探测草稿；数据源配置弹窗中的“测试连接”会先调用 `saveSource(false)` 保存密钥和选项再探测。

## 修改相关模块后的验证清单

改动上述区域后，请运行 `test_bibliometrics.py`、任务恢复与导入边界检查、`npm --prefix web run typecheck`，以及 `web/tests/browser/` 下的 `shell.spec.ts`、`settings.spec.ts`、`records.spec.ts` 和 `reviews.spec.ts`。如需评估 3,000～10,000 篇文献规模下的本地计量计算耗时，可运行 `backend/scripts/benchmark_bibliometrics.py`。
