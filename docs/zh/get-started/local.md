# 在本地完成第一次检索

大约 5 分钟即可在自己电脑上装好 PaperSeek 社区版、连上大模型，并把一个研究问题变成按相关度排序的文献清单。

不想装环境？可以直接[在线完成第一次检索](online.md)。更习惯用容器部署？请看 [Docker Compose 部署说明](../self-hosting/index.md#docker-compose)。

## 1. 安装 PaperSeek

需要 **Python 3.12 或更高版本**。建议在独立虚拟环境中安装，避免与其他 Python 项目冲突：

::: code-group
~~~bash [macOS / Linux]
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "paperseek==1.0.0"
~~~
~~~powershell [Windows PowerShell]
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "paperseek==1.0.0"
~~~
:::

安装包已自带构建好的前端网页，直接运行无需安装 Node.js（只有从源码修改前端界面时才需要构建前端，见[参与贡献](../developers/contributing.md)）。

## 2. 启动本地服务

~~~bash
paperseek serve
~~~

在浏览器中打开 **[http://127.0.0.1:8765](http://127.0.0.1:8765)**，使用期间保持该终端窗口运行即可。

## 3. 添加模型连接

检索规划和文献打分都需要连接一个语言模型（LLM）：

1. 点击左侧栏底部的 **设置**，进入 **模型 API** 页面。
2. 点击 **添加连接**，类型保持 **LLM**，选择你使用的**服务商**和**模型**：
   - 内置了 **DeepSeek**、**阿里云百炼（DashScope）**、**硅基流动（SiliconFlow）**、**Moonshot（Kimi）**、**智谱**、**火山引擎**、**腾讯混元**、**百度千帆**、**魔搭（ModelScope）**、**中国科技云**、**OpenAI**、**Anthropic**、**Google**、**OpenRouter**、**NVIDIA** 以及本地 **Ollama**（默认 `http://127.0.0.1:11434/v1`，无鉴权时密钥留空即可）等预设。
   - 若选择 **自定义（Custom）** 兼容接口，请展开 **高级** 核对 **接口地址**（通常以 `/v1` 结尾）和 **接口类型**（绝大多数兼容接口选 `openai_chat`；OpenAI 官方 `/responses` 选 `openai_responses`；Claude 原生 `/v1/messages` 选 `anthropic_messages`）。
3. 填入 **API 密钥**，可先点 **测试连接** 验证连通性，确认无误后点击 **保存**。
4. 确认该连接已被选入页面上方的 **默认使用 → 检索与评分**。

## 4. 发起第一次检索

点击左侧栏的 **文献检索**：

1. **选择数据源：** **OpenAlex**、**arXiv**、**Crossref**、**PaperHub（计算机顶会）**、**国家哲学社会科学学术期刊数据库**和**中华医学期刊库**无需填写数据源密钥，开箱即用。
   - *小贴士：* 跨学科检索建议先用 **OpenAlex**（还支持引用扩展）。如果后续检索较频繁，可以免费申请一个 [OpenAlex API Key](https://openalex.org/settings/api)，在 **设置 → 数据源 → OpenAlex → 配置** 中保存，避免与他人共用匿名限额。
2. **检索预算保持 `自动`（推荐）：** 系统会根据问题复杂度自动挑选合适档位。
3. **输入一个具体的研究问题**，例如：

   > 不同资金支持机制如何影响开源软件的长期维护？

4. 点击 **开始检索**（或按 **Ctrl+Enter / ⌘+Enter**）。你可以在 **运行过程** 标签页实时查看意图解析、多轮检索式迭代、候选召回和模型评分进度。

## 5. 查看与导出结果

检索完成后切换到 **检索结果** 标签页：

- 浏览每篇文献的摘要、相关度评分与**排序理由**，也可以按分数、是否有摘要/PDF、期刊分区（中科院 / JCR / CCF / 北大核心 / CSSCI）或顶会录用（Oral / Spotlight）筛选。
- 点击右上角 **导出全部**（或勾选部分文献后在底部栏点 **导出所选**），支持导出 **BibTeX**、**RIS**（可直接导入 Zotero / EndNote）、**CSV** 和 **JSON**。
- 点击工具栏上的 **计量分析**，可对本次抓回的完整去重候选集统计年份趋势、分区分布和关键词/文献耦合网络；勾选 2–256 篇有摘要的文献后点击 **用所选创建综述**，即可体验[基于摘要的综述起草](../guide/reviews.md)。

所有检索、计量分析和综述都会自动保存在本机 `~/.paperseek/` 目录下，随时可从左侧栏各模块的历史记录中重新打开。

## 遇到问题时如何自检？

如果服务启动异常，或者你准备通过环境变量使用命令行 / MCP，可以先在终端跑一次离线配置检查：

~~~bash
paperseek doctor --json
~~~

如果遇到 HTTP 401/404/429 报错、国内网络访问受限需配代理、或检索耗时较长，请参考[故障排查与常见问题](../reference/troubleshooting.md)。

## 下一步

- [模型与排序](../guide/models.md) — 各模型协议区别、连接本地 Ollama，以及接入 Embedding + Rerank 或 Jev 决策模型初排序。
- [数据源](../guide/sources.md) — 11 个中英文数据库对比、免费 API Key 申请入口与网络代理设置。
- [部署与运维](../self-hosting/index.md) — Docker Compose 部署、局域网与反向代理访问、数据目录备份。
