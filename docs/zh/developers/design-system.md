# 界面规范

PaperSeek 工作区参考 [shadcn/ui](https://ui.shadcn.com/)（`new-york` 与 `neutral` 中性色调）的视觉设计，直接使用原生 CSS 变量与 Vue 3 组件实现，不依赖外部 CSS 框架或 React 运行时。

## 样式与公共组件归属

以下路径均相对于 `web/src/`：

| 层次 | 包含内容 | 文件路径 |
| --- | --- | --- |
| **设计变量（Tokens）** | 浅色与深色主题色、图表色板、圆角、阴影与字体栈（如 `--background`、`--muted-foreground`、`--radius-md`） | `styles/ui.css`（`:root`、`[data-theme="dark"]`） |
| **基础控件样式** | 按钮（`.btn`）、输入框（`.input`）、选择框（`.select`）、卡片（`.card`）、徽标、标签页、表格、列表、统计卡与进度条 | `styles/ui.css` |
| **外壳与浮层** | 页面滚动容器、侧栏收起、移动端抽屉、对话框、下拉菜单、列表框、提示（Toast）与骨架屏 | `styles/app.css` |
| **字体资源** | 自托管 `Geist` 与 `Geist Mono`，中文回退至系统无衬线字体 | `styles/fonts.css` |
| **共享 Vue 组件** | `UiSelect`、`UiMenu`、`UiSheet`、`AppDialog`、`Disclosure`、`StatusBadge`、`ProviderLogo`、`Toaster`、`Icon` | `components/`、`lib/theme.ts` |

## 布局与样式规则

- **复用设计变量**：在业务组件中统一引用 `styles/ui.css` 定义的 CSS 变量，不硬编码颜色、圆角或阴影数值。
- **复用基础控件与公共组件**：新增样式类前优先组合 `.btn`、`.input`、`.select`、`.card`、`.field`、`.page`、`.hdr` 及 `components/` 下的通用组件；页面专属样式就近写在对应组件内，不在全局样式表末尾堆叠覆盖规则。
- **字号与移动端防缩放**：常规正文与控件采用 `14px` 字号 / `20px` 行高，辅助元数据为 `12px`；视口宽度小于 `900px` 时输入框字号自动切换为 `16px`，避免移动端浏览器聚焦输入框时自动放大页面。长篇综述正文保留适合长文阅读的字号与行高。
- **侧栏与滚动区域**：桌面端侧栏宽度为 `288px` 并支持完全收起，视口小于 `900px` 时切换为抽屉浮层。主内容容器负责页面主滚动，侧栏历史列表、弹窗、图谱画布与定高列表可各自独立滚动。
- **可访问性、色彩与深色模式**：错误、状态与选中态除颜色外须同时配备文本或图标（引用图谱节点同时以几何形状区分角色）。网络图使用分类色板，分布柱状图使用蓝色图表色板。工作区支持 **浅色**、**深色** 与 **跟随系统** 三种外观模式（由 `lib/theme.ts` 管理根节点 `[data-theme="dark"]` 变量），服务商图标采用 `currentColor` 单色矢量路径以自适应明暗主题。

在线版共用 `web/src/` 前端代码，共享界面变更统一在本仓库完成。

## 界面变更验证

在 `web/` 目录下执行 `npm run typecheck`、`npm run build` 与 `npm run test:browser`，并在实际浏览器中分别验证桌面端与手机端视口宽度下的显示效果。
