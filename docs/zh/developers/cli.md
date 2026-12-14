# 命令行（CLI）

`paperseek` 命令行工具与网页端共用同一套检索引擎和本地 SQLite 数据库——在终端跑出的检索记录，打开网页端的 **检索历史** 就能直接筛选、看图谱或起草综述。

## 六个子命令

| 命令 | 用途 |
| --- | --- |
| `paperseek serve` | 启动本地 Web 界面与 `/api/v1` 服务（默认同时在进程内启动后台 Worker） |
| `paperseek worker` | 针对指定 SQLite 数据库运行独立后台任务执行器 |
| `paperseek search` | 在终端发起一次文献检索，向标准输出打印结构化 JSON 结果 |
| `paperseek doctor` | 离线检查 Python 环境、数据库读写权限与 `PAPERSEEK_*` 配置状态 |
| `paperseek migrate` | 执行数据库表结构升级，或从 `0.2.x` 迁移历史库与 `.env` 文件 |
| `paperseek version` | 打印当前安装的 PaperSeek 版本号 |

随时可通过 `paperseek <子命令> --help` 查看完整命令行参数。

## 1. 在终端设置模型与数据源环境变量

为了避免把 API Key 明文留在 Shell 历史记录里，`paperseek search` 从当前终端进程的环境变量中读取密钥：

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_LLM_API_TYPE="openai_chat"
export PAPERSEEK_LLM_BASE_URL="https://api.deepseek.com"
export PAPERSEEK_LLM_MODEL="deepseek-chat"
export PAPERSEEK_LLM_API_KEY="<你的模型密钥>"
# 可选：免费申请的 OpenAlex Key，避免共用匿名限速池
export PAPERSEEK_OPENALEX_API_KEY="<你的OpenAlex密钥>"

paperseek doctor --json
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_LLM_API_TYPE = "openai_chat"
$env:PAPERSEEK_LLM_BASE_URL = "https://api.deepseek.com"
$env:PAPERSEEK_LLM_MODEL = "deepseek-chat"
$env:PAPERSEEK_LLM_API_KEY = "<你的模型密钥>"
# 可选：免费申请的 OpenAlex Key，避免共用匿名限速池
$env:PAPERSEEK_OPENALEX_API_KEY = "<你的OpenAlex密钥>"

paperseek doctor --json
```
:::

全部环境变量（包括各数据源密钥与网络代理）详见[配置参考](../reference/configuration.md)。

## 2. 在终端执行文献检索

```sh
paperseek search "不同资金支持机制如何影响开源软件的长期维护？" \
  --source openalex \
  --search-budget medium \
  --output json
```

常用检索参数：

- **`--source`（数据源 ID）：** `openalex`、`arxiv`、`crossref`、`semanticscholar`、`pubmed`、`googlescholar`、`paperhub`、`wos`、`wanfang`、`nssd`、`yiigle`。
- **`--search-budget`（预算档位）：** `fast`、`medium`、`high`、`max`。
- **学科过滤与范围提示：**
  - 支持原生学科分类的数据源（`openalex`、`arxiv`、`wos`）可重复传入 `--field-id`：

    ```sh
    paperseek search "Efficient long-context language models" --source arxiv --field-id cs.CL --search-budget fast --output json
    ```

  - 其他数据源使用 `--field-hint "研究领域关键词"` 提供文本引导。
- **引用扩展（仅 `openalex`）：** `--citation-enabled`（默认开启）或 `--no-citation-enabled`。
- **单次模型参数覆盖：** `--llm-provider`、`--llm-api-type`、`--llm-model`、`--llm-base-url`。

> **跨平台重定向防乱码设计：** 直接在终端窗口运行时，JSON 会直接显示中文原文；当你将输出通过管道传给其他程序或重定向到文件（如 `> result.json`）时，会自动采用 ASCII `\uXXXX` 转义写出，彻底避免 Windows PowerShell / CMD 不同代码页导致中文乱码。

## 3. 指定统一数据库路径

默认数据库位于 `~/.paperseek/paperseek.db`。如需更换存储位置并让 Web 界面、CLI 与 MCP 服务共享同一份历史数据，统一传入 `--database`（或设置环境变量 `PAPERSEEK_DATABASE`）即可：

```sh
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db --port 8765
```

拆分运行 `serve --no-worker` 与独立 `paperseek worker` 的方式见[部署与运维](../self-hosting/index.md)；`0.2.x` 老数据迁移命令见[升级至 1.0.0](../self-hosting/upgrade.md)。
