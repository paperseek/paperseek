# 升级至 1.1.4

- **正在使用 `1.0.x`、`1.1.x` 或 1.0 测试版？** 请参见[从 1.0 / 1.1 升级](#from-an-earlier-1-0-beta)，支持直接原地更新，无需手动迁移数据库。
- **使用 [PaperSeek 在线版](https://paperseek.app/)？** 在线版由平台单独更新。
- **从本地 `0.2.x` 版本升级？** 请按[从 0.2.x 迁移至 1.1.4](#从-0-2-x-迁移至-1-0-0)执行一次性数据迁移。

---

## 从 1.0 / 1.1 升级 {#from-an-earlier-1-0-beta}

`1.0.0`、`1.1.x` 及 1.0 测试版均支持原地升级，首次启动时会自动应用 SQLite 表结构更新。

### 升级前配置核对

- **检查模型接口地址格式**：确认 `PAPERSEEK_LLM_BASE_URL`（以及已保存连接）为标准 `http(s)://` 地址，不含 `user:pass@` 认证信息、`?...` 查询参数或 `#...` 片段；API 密钥统一通过 `PAPERSEEK_LLM_API_KEY` 或连接密钥字段传入。
- **配置访问主机名白名单**：服务端默认仅接受 `localhost` 与 IP 地址访问；若通过反向代理域名或局域网主机名（如 `papers.example.org`、`workstation.local`）访问服务，需将该名称加入 `PAPERSEEK_ALLOWED_HOSTS`（详见[网络访问与反向代理](index.md#network-access)）。
- **确认 Docker 监听地址**：`compose.yaml` 默认仅绑定本机 `127.0.0.1:8765`；如需允许外部设备访问容器，请在 `.env` 中设置 `PAPERSEEK_HOST=0.0.0.0` 并配置外层访问保护。

### 升级步骤

1. **停止进程并备份数据**：等待运行中的检索与综述任务完成（或手动取消），停止 `paperseek serve` / `worker` 或 Docker 容器，完整备份整个数据目录（包含 `paperseek.db`、`artifacts/`、`credentials.master.key` 及 `journal-metrics/`）。
2. **安装 `1.1.4` 版本**：
   - **Python（`pip`）环境**：

     ```sh
     python -m pip install --upgrade "paperseek==1.1.4"
     ```

     *（如同时使用 MCP 服务，请一并升级：`python -m pip install --upgrade "paperseek==1.1.4" "paperseek-mcp==1.1.4"`。）*
   - **Docker Compose 环境**：在 `.env` 中将 `PAPERSEEK_VERSION` 设为 `1.1.4`（若从 `beta1` 升级，请同步更新仓库最新的 `compose.yaml`），随后执行：

     ```sh
     docker compose pull
     docker compose up -d
     ```

3. **验证版本**：启动服务，在终端执行 `paperseek version` 确认版本号为 `1.1.4`。

### 升级后行为说明

- **检索框参考附件解析（`1.1.4`）**：`1.1.4` 新增基于 `LiteParse`（`PDFium` + `Tesseract`）的本地参考附件解析，用于辅助检索意图识别，无需执行任何手动数据库迁移。带文字层的 PDF、`.docx`、`.xlsx` 与纯文本 / 题录文件升级后立即可用；如需解析 `.doc` / `.pptx` 等传统 Office 文档或扫描件 OCR，可按需配置可选的 [LibreOffice 与 Tesseract 语言包](index.md#attachment-tools)。
- **设置分区与已保存连接兼容**：`1.1.3` 将本地数据管理与偏好设置整合至 **通用设置**，并在 **模型服务** 中按文献检索、文献核验、综述写作分别管理默认模型与联网搜索连接；此前版本保存的全部连接（包括已从新建预设列表中移除的中国科技云、火山引擎向量等旧预设）均自动保持可用并支持继续编辑。
- **并发执行上限**：默认支持最多 4 个检索与综述任务并发执行（可通过 `PAPERSEEK_MAX_CONCURRENT_RUNS` 调整）。
- **期刊分区与开放获取链接**：首次检索结束时会自动从 GitHub 下载 ShowJCR 及北大核心 / CSSCI 分区表至数据库同级的 `journal-metrics/` 目录（若网络无法直连 GitHub，可在 **设置 → 通用设置 → 网络代理** 中配置代理，或手动导入本地 CSV）。`beta5` 之前保存的历史记录不含分区标签，重新执行检索即可生成标签；在 **设置 → 数据源设置 → 开放获取链接** 中配置联系邮箱即可启用 Unpaywall 开放获取 PDF 查询。
- **`beta4` 之前未生成正文的综述草稿**：尚未生成任何正文章节的旧综述项目，下次生成大纲时会重新执行摘要证据提取；已包含正文章节的综述保留原有证据不变。

---

## 从 0.2.x 迁移至 1.1.4 {#从-0-2-x-迁移至-1-0-0}

与 `0.2.x` 相比，PaperSeek `1.1.4` 对 Python 3.12+ 后端架构、Vue 3 前端工作区、`/api/v1` 接口规范与 CLI 命令体系进行了重构。原有内部导入路径与旧接口不再保留，但**历史检索记录**与 **`.env` 环境变量文件**可通过 `paperseek migrate` 命令完成一次性迁移。

| 变更范围 | 从 `0.2.x` 升级至 `1.1.4` 的要求 |
| --- | --- |
| **Python 运行时** | 需使用 **Python 3.12 或更高版本**，建议创建全新的虚拟环境 |
| **CLI 子命令** | 统一为 `serve`、`worker`、`search`、`doctor`、`migrate`、`version` 六个子命令（请同步更新调用过废弃旧命令的脚本） |
| **API 与 MCP** | HTTP 接口路径统一至 `/api/v1`；使用 MCP 时需安装同版本的 `"paperseek-mcp==1.1.4"` |
| **环境变量** | 通过 `paperseek migrate --legacy-env` 一次性转换为新版 `PAPERSEEK_*` 变量名称 |
| **SQLite 数据库** | 停止 `0.2` 进程后，使用 `paperseek migrate --from-v0.2` 显式迁移数据库 |

### 1. 备份旧版数据并安装 1.1.4

1. 等待或取消 `0.2` 中正在执行的任务，停止旧版服务进程，将旧数据库目录与 `.env` 文件复制备份至源码目录之外。
2. 使用 Python 3.12+ 创建新的虚拟环境，安装 `"paperseek==1.1.4"`。

### 2. 迁移 0.2 数据库

执行迁移时建议显式指定源路径、目标路径与备份路径，以便在不修改原始文件的前提下核验迁移结果：

```sh
paperseek migrate \
  --from-v0.2 /backup/old-paperseek.db \
  --database /data/paperseek/paperseek.db \
  --backup /backup/old-paperseek.v02.db
```

核对终端输出的迁移报告无误后，再将正式服务指向 `/data/paperseek/paperseek.db`。

### 3. 转换旧版环境变量文件

环境变量转换需作为独立命令执行（请勿与 `--from-v0.2` 数据库迁移参数混用）：

```sh
paperseek migrate --legacy-env /backup/old.env --output-env /private/paperseek.env
```

检查输出报告中的已转换项与 `ignored_settings` 忽略项（报告仅输出变量名，不输出密钥明文）。生成的文件可交由 Docker Compose 加载，或导入服务管理器的进程环境（直接启动 `paperseek serve` 不会自动读取工作目录下的 `.env`）。请勿将包含真实密钥的 `.env` 文件或迁移记录提交至版本库。

### 4. 验证新环境

```sh
paperseek version
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db
```

访问 `http://127.0.0.1:8765`，检查迁移后的历史记录浏览与导出功能是否正常，并执行一次 `快速` 预算检索以验证模型连通性。

## 版本回退说明

如需回退至旧版本，请先停止所有 `1.1.4` 进程，随后将**升级前备份的完整数据目录**与**对应的旧版运行环境/镜像标签**一并恢复。请勿使用旧版程序直接打开已向前迁移的 SQLite 数据库文件。

### 临时用 1.1.2 读取核验历史

若需在 `1.1.2` 与 `1.1.3` 之间临时使用旧版程序只读核对核验记录，请在停止所有写入进程并**完整备份数据目录**后，使用 **`1.1.3` 的 Python 环境**针对数据库独立副本执行转换（省略 `--apply` 可先执行只读预演）：

```sh
# 1. 生成供 1.1.2 只读查看的兼容投影（原始 1.1.3 数据保留在同一行的 result_v113 列）
python -m paperseek_community.verification_rollback prepare /path/to/copy.db --apply

# 2. 切回 1.1.3 前，先停止 1.1.2 进程并恢复完整 1.1.3 字段
python -m paperseek_community.verification_rollback restore /path/to/copy.db --apply
```

::: warning 只读副本注意事项
在 `1.1.2` 打开该副本期间**仅限只读查看**，请勿编辑、删除或重试核验批次。若旧版兼容列被改写，`restore` 会自动中止并回滚事务以保护数据，需对照备份人工核查。该工具仅处理引文核验结果表，不涉及模型连接或其他历史数据。
:::
