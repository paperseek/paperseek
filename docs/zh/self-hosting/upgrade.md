# 升级至 1.0.0

- **正在使用更早的 `1.0` 测试版？** 直接看下方[从 1.0 测试版原地升级](#from-an-earlier-1-0-beta)即可，无需手动迁移数据库。
- **使用 [PaperSeek 在线版](https://paperseek.app/)？** 云端已自动升级，无需任何本地操作。
- **从本地 `0.2.x` 老版本升级？** 请按本页后半部分的[从 0.2.x 迁移至 1.0.0](#从-0-2-x-迁移至-1-0-0)执行一次性数据迁移。

---

## 从更早的 1.0 测试版升级 {#from-an-earlier-1-0-beta}

所有 `1.0.0-beta*` 版本均可直接原地升级，首次启动时会自动完成数据库表结构更新。

### 重启前快速检查三件事

- **检查模型接口地址格式：** 确认环境变量 `PAPERSEEK_LLM_BASE_URL`（以及已保存连接）是干净的 `http(s)://` 地址，不含 `user:pass@` 账密、`?...` 查询参数或 `#...` 片段；密钥统一放在 `PAPERSEEK_LLM_API_KEY` 或界面密钥框中。
- **使用域名或主机名访问时配置白名单：** 1.0.0 默认放行 `localhost` 和纯 IP 访问；如果你通过反向代理域名或局域网计算机名（如 `papers.example.org`、`my-pc.local`）打开页面，请将该主机名加入 `PAPERSEEK_ALLOWED_HOSTS`（详见[网络访问](index.md#network-access)）。
- **Docker 跨设备访问：** 当前 `compose.yaml` 默认仅绑定本机 `127.0.0.1:8765`；如需让其他设备访问容器，请在 `.env` 中设置 `PAPERSEEK_HOST=0.0.0.0` 并做好外层访问保护。

### 升级步骤

1. **停止服务并备份数据：** 等待运行中的检索/综述结束（或手动取消），停止 `paperseek serve` / `worker` 或 Docker 容器，完整备份整个数据目录（包含 `paperseek.db`、`artifacts/`、`credentials.master.key` 及 `journal-metrics/`）。
2. **安装 `1.0.0` 正式版：**
   - **Python（`pip`）环境：**

     ```sh
     python -m pip install --upgrade "paperseek==1.0.0"
     ```

     *（若同时安装了 MCP 服务，请一并升级：`python -m pip install --upgrade "paperseek==1.0.0" "paperseek-mcp==1.0.0"`。）*
   - **Docker Compose 环境：** 在 `.env` 中将 `PAPERSEEK_VERSION` 设为 `1.0.0`（若从 `beta1` 升级，建议同步拉取仓库最新的 `compose.yaml`），然后执行：

     ```sh
     docker compose pull
     docker compose up -d
     ```

3. **确认版本：** 启动服务，并在终端执行 `paperseek version` 确认输出为 `1.0.0`。

### 从早期 beta 升上来后的新变化提示

- **并发任务：** 默认最多支持 4 个检索和综述任务同时运行（可通过 `PAPERSEEK_MAX_CONCURRENT_RUNS` 调整）。
- **期刊分区与开放获取 PDF：** 首次检索时会自动从 GitHub 下载 ShowJCR 及北大核心 / CSSCI 目录至数据库同级的 `journal-metrics/` 文件夹（若访问 GitHub 受限，可在 **设置 → 通用 → 网络代理** 中配好代理，或手动导入 CSV）。`beta5` 之前保存的旧检索结果不含分区标签，重新跑一次即可打标；在 **设置 → 数据源 → 开放获取链接** 中填入联系邮箱还能自动开启 Unpaywall 免费 PDF 查找。
- **`beta4` 之前未动笔的综述草稿：** 尚未生成任何正文章节的旧综述，下次点“生成大纲”时会重新提取一次摘要证据；已写有正文的综述保留原有证据不变。

---

## 从 0.2.x 迁移至 1.0.0 {#从-0-2-x-迁移至-1-0-0}

相比 `0.2.x`，PaperSeek `1.0.0` 完成了从后端架构、Vue 3 工作区到接口体系的全面重构。代码内部导入路径和旧接口不再兼容，但你的**历史检索记录**与 **`.env` 环境变量**均可通过内置的 `paperseek migrate` 命令一键迁移。

| 变更维度 | 从 `0.2.x` 升级至 `1.0.0` 需要做的调整 |
| --- | --- |
| **Python 版本** | 需要 **Python 3.12 或更高版本**，建议新建干净的虚拟环境 |
| **命令行入口** | 统一为 `serve`、`worker`、`search`、`doctor`、`migrate`、`version` 六个子命令（请同步更新调用过废弃旧命令的脚本） |
| **API 与 MCP** | HTTP 接口升级为 `/api/v1`；需要 MCP 时安装同版本的 `"paperseek-mcp==1.0.0"` |
| **环境变量** | 用 `paperseek migrate --legacy-env` 一次性转换为新的 `PAPERSEEK_*` 变量名 |
| **SQLite 数据库** | 停掉 `0.2` 服务后，用 `paperseek migrate --from-v0.2` 显式迁移历史数据 |

### 1. 备份旧数据并在新环境中安装 1.0.0

1. 等待或停止 `0.2` 中正在执行的任务，关闭旧服务进程，把旧版数据库目录和 `.env` 文件复制备份到仓库目录之外。
2. 使用 Python 3.12+ 创建新的虚拟环境，安装 `"paperseek==1.0.0"`。

### 2. 迁移 0.2 数据库

建议显式指定源库、新目标库和备份路径，这样原文件完全不受影响，方便先检查迁移效果：

```sh
paperseek migrate \
  --from-v0.2 /backup/old-paperseek.db \
  --database /data/paperseek/paperseek.db \
  --backup /backup/old-paperseek.v02.db
```

执行后查看终端输出的迁移摘要，确认历史记录条数无误。

### 3. 转换旧版 `.env` 配置文件

配置文件转换需单独执行一条命令（不要与 `--from-v0.2` 数据库参数混在同一条命令里）：

```sh
paperseek migrate --legacy-env /backup/old.env --output-env /private/paperseek.env
```

查看输出报告中的已转换项与已忽略项（报告仅列出变量名，不会打印密钥明文）。转换生成的 `.env` 可直接交给 Docker Compose 加载；若在终端直接启动 `paperseek serve`，请将变量导入进程环境（或在启动网页后直接在 **设置** 页保存连接）。请注意不要将含有真实密钥的 `.env` 提交到 Git。

### 4. 启动并验证新环境

```sh
paperseek version
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db
```

打开 `http://127.0.0.1:8765`，抽查一条迁移过来的历史记录能否正常浏览与导出，再跑一次 `快速` 预算的新检索确认模型连接正常，即可正式切换。

## 版本回退注意事项

万一需要回退到旧版本，请先彻底停止 `1.0.0` 的所有进程，然后将**升级前备份的完整数据目录**与**旧版运行环境/镜像版本**一并恢复——切勿让旧版程序直接打开已经执行过向前迁移的新数据库文件。
