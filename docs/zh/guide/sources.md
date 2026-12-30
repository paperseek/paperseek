# 数据源

PaperSeek 集成了 **12 个中英文学术数据库**。不同数据源在学科范围、摘要完整度、筛选维度与访问凭据上存在差异，建议在发起检索前按研究领域选择对应的数据源。

## 数据源目录

| 数据源 | 主要覆盖范围 | 社区版密钥要求 | 在线版自带密钥 | 说明 |
| --- | --- | --- | --- | --- |
| [OpenAlex](https://openalex.org/) | 跨学科综合检索与引用网络 | 建议配置 *（免费）* | 必填 | 覆盖面广，支持官方学科筛选及前向/后向引用扩展 |
| [arXiv](https://arxiv.org/) | 计算机、物理、数学、统计等预印本 | 无需密钥 | 无需密钥 | 支持分类过滤（如 `cs.CL`），提供完整摘要与 PDF 直链 |
| [Crossref](https://www.crossref.org/) | 出版商书目元数据与 DOI 核查 | 无需密钥 | 无需密钥 | 出版商 DOI 注册库（部分出版商未开放摘要字段） |
| [DataCite](https://support.datacite.org/docs/queries) | 有 DOI 的数据集、软件、报告和论文 | 无需密钥 | 无需密钥 | 每个必选概念命中一个同义词即可，概念之间取交集 |
| [Semantic Scholar](https://www.semanticscholar.org/) | 跨学科学术图谱检索 | 可选 | 必填 | 摘要、被引次数与跨库标识符（DOI / PMID / arXiv）覆盖较完整 |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | 生物医学、临床研究与生命科学 | NCBI Key 可选 | 必填 | 生物医学文献索引，提供 PMID 与结构化摘要 |
| Google Scholar（经 [Serper](https://serper.dev/)） | Google Scholar 网页学术检索 | 需配置 Serper Key | 必填 | 通过 Serper API 检索，返回结果以网页摘要片段为主 |
| PaperHub（含 OpenReview 补充） | 计算机顶会（ICLR / ICML / NeurIPS / AAAI 等） | 无需密钥 | 无需密钥 | 整合 PaperHub 顶会索引与 OpenReview 已录用论文，含 Oral / Spotlight / Poster 标签 |
| [Web of Science Starter](https://developer.clarivate.com/apis/wos-starter) | 机构授权的 WoS 核心合集 | 需配置 Clarivate Key | 必填 | 支持官方 WoS 学科分类与子库选择（如 `WOS`） |
| [万方数据](https://www.wanfangdata.com.cn/) | 中文期刊论文、学位论文与会议论文 | 需配置万方 AppKey | 必填 | 中文多学科综合覆盖，采用中文构建检索式 |
| [国家哲学社会科学学术期刊数据库](https://www.ncpssd.cn/) | 中文哲学社会科学期刊 | 无需密钥 | 无需密钥 | 采用中文构建检索式，返回题名、主题词与中文摘要 |
| [中华医学期刊库](https://www.yiigle.com/) | 中华医学会系列临床与医学期刊 | 无需密钥 | 无需密钥 | 采用中文构建检索式，返回中文题录与摘要 |

### 各版本密钥规则

- **社区版（本地 / 自部署）**：**arXiv**、**Crossref**、**DataCite**、**PaperHub**、**国家哲社科**与**中华医学期刊库**无需配置密钥；**OpenAlex**、**PubMed** 与 **Semantic Scholar** 支持匿名访问，高频检索时建议配置免费申请的 API Key，以避免公共匿名限流。
- **在线版（PaperSeek 服务）**：常规数据源访问由平台统一提供；如需检索 **Web of Science** 或**万方数据**，需在 **设置 → 数据源设置** 中保存个人密钥。
- **在线版（自带密钥）**：除 **arXiv**、**Crossref**、**DataCite**、**PaperHub**、**国家哲社科**与**中华医学期刊库**外，凡支持密钥的数据源（包括 OpenAlex、PubMed、Semantic Scholar）均需在 **设置 → 数据源设置** 中配置自有密钥。

## 数据源选型建议

- **综合或跨学科主题**：优先选择 **OpenAlex**，兼顾期刊与预印本覆盖并支持引用链扩展。
- **计算机科学与人工智能**：筛选已录用顶会论文及 Oral / Spotlight 标签可选择 **PaperHub**；检索最新预印本与技术报告可选择 **arXiv**。
- **临床医学与生命科学**：英文文献选择 **PubMed**，中文医学核心期刊选择**中华医学期刊库**。
- **中文学术文献**：人文社会科学可直接选择无需密钥的**国家哲学社会科学学术期刊数据库**；跨学科中文期刊与学位论文选择**万方数据**。
- **DOI 与正式出版元数据核查**：选择 **Crossref**。

## 中文数据库查询构建

选择**万方数据**、**国家哲社科**或**中华医学期刊库**时，无论输入的研究问题为中文还是英文，系统均采用**中文学术术语**生成检索计划、概念组与检索式（`SGLT2`、`COVID-19` 等通用英文缩写保持原样）。

三个数据库分别生成对应的查询语法：

| 中文数据库 | 生成的检索式格式 |
| --- | --- |
| **万方数据** | 万方 PQ 布尔表达式，例如 `(数字治理 OR 数字化治理) AND 乡村振兴`；按需添加 `标题:`、`关键词:` 或 `摘要:` 字段限定 |
| **国家哲学社会科学学术期刊数据库** | 由 `AND`、`OR`、`NOT` 连接的中文检索词，同时在题名、主题词与摘要中匹配 |
| **中华医学期刊库** | 2–4 个以空格分隔的核心中文词（该库要求所有词同时匹配且不支持 `OR`，因此每个概念保留一个核心词） |

国家哲社科与中华医学期刊库仅读取公开题录与摘要信息，不下载全文文件。

## 配置密钥、测试连通性与多密钥轮询

进入 **设置 → 数据源设置**，点击目标数据源行的 **配置**（或 **配置密钥**），填写 API Key 或联系邮箱后点击 **保存**。

::: info 连接测试保存说明
在单个数据源的配置弹窗中点击 **测试连接** 时，系统会**先保存当前输入的密钥与选项**，再执行连通性探测；若测试失败或随后关闭弹窗，如需修改或清除已保存密钥，请重新打开 **配置** 操作。数据源列表页中的 **测试** 与 **全部测试** 则直接使用已保存的配置，不会写入表单草稿。
:::

- **API Key 申请入口**：
  - [OpenAlex API 设置（免费）](https://openalex.org/settings/api)
  - [NCBI / PubMed API 说明（免费）](https://www.ncbi.nlm.nih.gov/books/NBK25497/)
  - [Semantic Scholar API Key 申请](https://www.semanticscholar.org/product/api#api-key-form)
  - [Serper 账户（用于 Google Scholar）](https://serper.dev/)
  - [Clarivate Web of Science Starter 申请](https://developer.clarivate.com/apis/wos-starter)
  - [万方数据 AppKey 申请](https://ai.wfdata.com/skills/api)
- **多密钥轮询**适用于所有可配置 API Key 的数据源。可直接粘贴多行密钥，或用逗号、分号或空白分隔。系统按首次出现的顺序去重，依次轮换每次请求的起始密钥。模型、搜索服务和数据源共用这套规则。收到 401 或明确表示密钥无效的 403 后，系统暂停该密钥并尝试下一把。普通 403 不停用密钥。429 按服务商要求暂缓使用，超时或服务端故障按退避策略重试。所有密钥都不可用时会停止请求。社区版在进程内保留状态，可在设置中重新测试密钥，验证成功后恢复使用。

## 零结果自动重试、共享节流与网络代理

社区版可用 `PAPERSEEK_CONTACT_EMAIL` 为 Crossref、DataCite 和 Open Library 提供联系邮箱。Crossref 优先使用数据源设置中填写的邮箱。在线版使用自带密钥时也可填写 Crossref 联系邮箱，留空则使用站点邮箱。Open Library 的联系信息只发送给该目录。

同一进程内，Crossref 的题名查询和 DOI 查询分别限速，共享并发上限。核验批次可以同时处理 4 条引文，国家哲社科和 DataCite 各自最多同时发出 2 个请求，遇到超时或服务繁忙会暂缓后续请求。

- **零结果自动扩检**：检索返回 0 篇文献时，系统会结合前序检索式命中情况及数据源反馈（如 PubMed 未识别短语提示），最多再执行 2 轮改写查询；每条改写检索式执行前均由模型校验核心概念与必需限制条件未被移除，若仍无匹配记录则正常结束并提示原因。
- **进程级共享节流**：同一 PaperSeek 进程内并发运行的所有任务共享数据源请求间隔与 `Retry-After` 冷却时间（例如无论并发运行多少个任务，对 arXiv 均维持每 3 秒 1 次请求）。若多路召回中某一辅助通道失败，已获取的候选文献仍会保留并在结果页显示警告提示。
- **网络代理配置**：当本地网络无法直连外部模型/数据库（或从 GitHub 下载期刊分区表超时），或共享出口 IP 触发数据源限流时，可在 **设置 → 通用设置 → 网络代理**（或通过环境变量 `PAPERSEEK_PROXY_URLS`）配置 HTTP(S) 代理池，并按大模型请求、按网络地址限速的数据源、其他数据源分别指定代理范围。详见[网络代理配置](../reference/configuration.md#网络代理)。

## 数据源元数据差异

各数据库返回的元数据字段覆盖范围不同：例如 Crossref 与 Web of Science Starter 的部分记录不含摘要，中文数据库记录大多不含英文 DOI（因此不适用基于 DOI 的 Unpaywall 查询）。如需基于检索结果生成[文献综述](reviews.md)，建议优先选用 **OpenAlex**、**arXiv**、**PubMed**、**Semantic Scholar**、**PaperHub** 或三个中文数据库等摘要覆盖较完整的来源。
