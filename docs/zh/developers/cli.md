# 命令行（CLI）

`paperseek` 命令行工具与 Web 界面共用同一套应用服务和本地 SQLite 数据库，通过命令行提交的检索任务会同步记录在本地 **检索历史** 中。

## 子命令一览

| 命令 | 说明 |
| --- | --- |
| `paperseek serve` | 启动本地 Web 界面与 `/api/v1` 服务（默认同时启动内嵌 Worker） |
| `paperseek worker` | 针对指定 SQLite 数据库运行独立后台 Worker 进程 |
| `paperseek search` | 在终端执行文献检索并输出结构化 JSON 结果 |
| `paperseek doctor` | 离线检查 Python 环境、数据库读写权限与 `PAPERSEEK_*` 配置状态 |
| `paperseek migrate` | 执行数据库表结构更新，或从 `0.2.x` 迁移数据库与 `.env` 文件 |
| `paperseek version` | 输出当前安装的 PaperSeek 版本号 |

可通过 `paperseek <子命令> --help` 查看各子命令的完整参数列表。

## 1. 配置环境变量凭据 {#环境变量配置}

CLI 从当前进程环境变量中读取模型与数据源 API Key，避免将密钥明文写入命令行参数或终端历史记录：

::: code-group
```sh [macOS / Linux]
export PAPERSEEK_LLM_API_TYPE="openai_chat"
export PAPERSEEK_LLM_BASE_URL="https://api.deepseek.com"
export PAPERSEEK_LLM_MODEL="deepseek-chat"
export PAPERSEEK_LLM_API_KEY="<你的模型密钥>"
# 可选：免费申请的 OpenAlex Key，避免公共匿名池限流
export PAPERSEEK_OPENALEX_API_KEY="<你的OpenAlex密钥>"

paperseek doctor --json
```
```powershell [Windows PowerShell]
$env:PAPERSEEK_LLM_API_TYPE = "openai_chat"
$env:PAPERSEEK_LLM_BASE_URL = "https://api.deepseek.com"
$env:PAPERSEEK_LLM_MODEL = "deepseek-chat"
$env:PAPERSEEK_LLM_API_KEY = "<你的模型密钥>"
# 可选：免费申请的 OpenAlex Key，避免公共匿名池限流
$env:PAPERSEEK_OPENALEX_API_KEY = "<你的OpenAlex密钥>"

paperseek doctor --json
```
:::

全部环境变量说明参见[配置参考](../reference/configuration.md)。

## 2. 执行文献检索

```sh
paperseek search "不同资金支持机制如何影响开源软件的长期维护？" \
  --source openalex \
  --search-budget medium \
  --output json
```

常用参数说明：

- **`--source`（数据源 ID）**：`openalex`、`arxiv`、`crossref`、`datacite`、`semanticscholar`、`pubmed`、`googlescholar`、`paperhub`、`wos`、`wanfang`、`nssd`、`yiigle`。
- **`--search-budget`（检索预算）**：`fast`、`medium`、`high`、`max`。
- **学科过滤与领域提示**：
  - 支持原生学科目录的数据源（`openalex`、`arxiv`、`wos`）可重复指定 `--field-id`：

    ```sh
    paperseek search "Efficient long-context language models" --source arxiv --field-id cs.CL --search-budget fast --output json
    ```

  - 其余数据源使用 `--field-hint "研究领域文本"` 提供检索式规划提示。
- **引用扩展（仅 `openalex`）**：`--citation-enabled`（默认开启）或 `--no-citation-enabled`。
- **单次模型参数覆盖**：`--llm-provider`、`--llm-api-type`、`--llm-model`、`--llm-base-url`。

::: info 重定向输出的字符编码
直接在交互式终端输出时，JSON 保留原始 Unicode 文本；当输出通过管道传递或重定向至文件（如 `> result.json`）时，自动采用 ASCII `\uXXXX` 转义格式写出，保证在 Windows 不同代码页与各类 Shell 环境下解析一致。
:::

## 3. 指定共享数据库路径

默认数据库路径为 `~/.paperseek/paperseek.db`。如需自定义路径并让 Web 界面、CLI 与 MCP 服务共用同一份历史记录，统一传入 `--database`（或设置环境变量 `PAPERSEEK_DATABASE`）：

```sh
paperseek doctor --database /data/paperseek/paperseek.db --json
paperseek serve --database /data/paperseek/paperseek.db --port 8765
```

分离部署 `serve --no-worker` 与独立 `paperseek worker` 的方式参见[部署与运维](../self-hosting/index.md)；`0.2.x` 数据迁移命令参见[升级至 1.2.0-rc2](../self-hosting/upgrade.md)。
