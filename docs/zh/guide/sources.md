# 数据源

PaperSeek 集成了 **11 个中英文学术数据库**。各数据库的学科覆盖、摘要完整度和密钥要求各有侧重，检索前选对数据源往往事半功倍。

## 11 个数据源总览

| 数据源 | 适用方向 | 社区版密钥要求 | 在线版自带密钥 | 特点说明 |
| --- | --- | --- | --- | --- |
| [OpenAlex](https://openalex.org/) | 跨学科综合检索与引用链追踪 | 建议配置 *（免费）* | 必填 | 覆盖面广，支持官方学科筛选与前向/后向引用扩展 |
| [arXiv](https://arxiv.org/) | 计算机、物理、数学、统计等预印本 | 无需密钥 | 无需密钥 | 支持分类筛选（如 `cs.CL`），自带完整摘要与 PDF 直链 |
| [Crossref](https://www.crossref.org/) | 出版商书目元数据与 DOI 核查 | 无需密钥 | 无需密钥 | 权威 DOI 出版登记库（不少出版商未向其开放摘要） |
| [Semantic Scholar](https://www.semanticscholar.org/) | 跨学科学术图谱检索 | 可选 | 必填 | 摘要、被引数与多库标识符（DOI / PMID / arXiv）较齐全 |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | 生物医学、临床研究与生命科学 | NCBI Key 可选 | 必填 | 权威生物医学索引，含 PMID 与结构化摘要 |
| Google Scholar（经 [Serper](https://serper.dev/)） | 谷歌学术广泛网页学术发现 | 需 Serper Key | 必填 | 适合搜灰色文献与宽泛线索（返回结果以网页摘要片段为主） |
| PaperHub（含 OpenReview 补充） | 计算机顶会（ICLR / ICML / NeurIPS / AAAI 等） | 无需密钥 | 无需密钥 | 整合 PaperHub 顶会库与 OpenReview 已录用论文，带 Oral / Spotlight / Poster 标签 |
| [Web of Science Starter](https://developer.clarivate.com/apis/wos-starter) | 机构授权的 WoS 核心合集 | 需 Clarivate Key | 必填 | 支持官方 WoS 学科分类与子库切换（如 `WOS`） |
| [万方数据](https://www.wanfangdata.com.cn/) | 中文期刊论文、学位论文与会议论文 | 需万方 AppKey | 需自备 Key | 中文多学科综合覆盖，全程中文检索式 |
| [国家哲学社会科学学术期刊数据库](https://www.ncpssd.cn/) | 中文人文社科期刊 | 无需密钥 | 暂不提供 | 全程中文检索式，含题名、主题词与中文摘要 |
| [中华医学期刊库](https://www.yiigle.com/) | 中华医学会系列临床与医学期刊 | 无需密钥 | 暂不提供 | 全程中文检索式，含中文题录与摘要 |

### 不同版本的密钥规则

- **社区版（本地 / 自部署）：** **arXiv**、**Crossref**、**PaperHub**、**国家哲社科**、**中华医学期刊库**完全无需密钥；**OpenAlex**、**PubMed** 和 **Semantic Scholar** 不填密钥也能直接检索，但高频使用时建议填上免费申请的 API Key，避免落入公共匿名限速池。
- **在线版（PaperSeek 服务）：** 常规数据源均由平台托管，无需配 Key；仅 **Web of Science** 和**万方数据**需要你在 **设置 → 模型服务** 中填入自己的密钥后使用。
- **在线版（自带密钥）：** 除 arXiv、Crossref、PaperHub 外，凡是支持密钥的数据源（含 OpenAlex、PubMed、Semantic Scholar）均需在 **设置 → 数据源** 中配置你自己的数据源密钥。

## 快速选库建议

- **综合话题或不确定发在哪些刊物：** 首选 **OpenAlex**，覆盖广且能开启引用扩展。
- **人工智能与计算机科学：** 想看已录用的顶会论文及 Oral / Spotlight 标签选 **PaperHub**；想追最新预印本和技术报告选 **arXiv**。
- **临床医学与生命科学：** 英文文献选 **PubMed**，中文医学核心临床研究选**中华医学期刊库**。
- **中文学术研究：** 人文社科直接用免密钥的**国家哲学社会科学学术期刊数据库**；跨学科期刊与硕博学位论文选**万方数据**。
- **核对 DOI 与正式发表卷期页码：** 选 **Crossref**。

## 中文数据库的原生检索机制

当你选用**万方数据**、**国家哲社科**或**中华医学期刊库**时，无论你输入的是中文还是英文问题，PaperSeek 都会直接用符合国内数据库标引习惯的**中文学术术语**制定检索计划并构造检索式（像 `SGLT2`、`COVID-19` 这类通用英文缩写会原样保留）。

系统会按三个数据库各自的语法规则生成查询：

| 中文数据库 | PaperSeek 自动构造的检索式格式 |
| --- | --- |
| **万方数据** | 万方 PQ 布尔表达式，如 `(数字治理 OR 数字化治理) AND 乡村振兴`；仅在锁定核心概念时按需加 `标题:`、`关键词:`、`摘要:` 限定 |
| **国家哲学社会科学学术期刊数据库** | 以 `AND`、`OR`、`NOT` 组合的中文检索词，同时匹配题名、主题词与摘要 |
| **中华医学期刊库** | 2–4 个以空格分隔的核心中文词（该库要求所有词同时出现、不支持 `OR`，因此每个核心概念精选一个代表词） |

国家哲社科和中华医学期刊库仅读取公开题录与摘要，不会下载全文文件。

## 配置密钥、测试连通性与多 Key 轮询

打开 **设置 → 数据源**，点击目标数据源右侧的 **配置**（或 **配置密钥**），填入 API Key 或礼貌池联系邮箱后点击 **保存**。

> **测试按钮小提示：** 在单个数据源的配置弹窗内点 **测试连接** 时，系统会**先把当前输入框里的密钥和选项保存下来**再发起探测（如果测试未通过，想改回或清空密钥，重新点开 **配置** 修改保存即可）。而在数据源列表页直接点 **测试** 或 **全部测试**，则只测试已保存的配置。

- **各平台 API Key 申请地址：**
  - [OpenAlex API Key（免费注册即领）](https://openalex.org/settings/api)
  - [NCBI / PubMed API Key（免费）](https://www.ncbi.nlm.nih.gov/books/NBK25497/)
  - [Semantic Scholar API Key 申请](https://www.semanticscholar.org/product/api#api-key-form)
  - [Serper 账号（用于 Google Scholar）](https://serper.dev/)
  - [Clarivate Web of Science Starter 申请](https://developer.clarivate.com/apis/wos-starter)
  - [万方数据 AppKey 申请](https://ai.wfdata.com/skills/api)
- **多 Key 自动轮询：** **OpenAlex** 与 **Google Scholar（Serper）** 的密钥框支持用逗号、分号或换行填入多个 Key，请求时会自动轮换使用。

## 零结果自动扩检、全局限速节流与网络代理

- **零结果智能扩检：** 如果某次检索返回 0 篇文献，系统会参考前序检索式及数据源反馈（如 PubMed 的未识别短语提示），最多再自动尝试 2 轮改写；每次改写执行前都会先用模型核对核心概念和限定条件未丢失，若仍无命中则会明确告知原因，而不会悄悄删掉你的关键限制词凑数。
- **进程级共享节流：** 同一 PaperSeek 服务内并发运行的多个任务会共享同一数据源的限速间隔与 `Retry-After` 冷却（例如无论同时跑几个检索，对 arXiv 都严格保持每 3 秒 1 次请求）。若多路召回中某个辅助通道临时报错，已拿到的候选文献会正常保留并在结果页附带提示。
- **网络代理（适合国内网络或共享 IP 环境）：** 如果你的网络无法直连国外模型/数据库（或从 GitHub 下载期刊分区表超时），又或者公共出口 IP 被 arXiv、OpenAlex 等限流，可在 **设置 → 通用 → 网络代理**（或通过环境变量 `PAPERSEEK_PROXY_URLS`）配置 HTTP(S) 代理池，支持分别勾选大模型请求、按 IP 限速的数据源和其他数据源。详见[网络代理配置说明](../reference/configuration.md#网络代理)。

## 不同数据源的元数据差异

不同数据库的字段完整度天然有所差别：例如 Crossref 和 Web of Science Starter 经常缺少论文摘要，中文数据库的记录大多没有英文 DOI（因此不会触发 Unpaywall 开放获取查询）。如果后续打算基于检索结果生成[文献综述](reviews.md)，优先推荐使用 **OpenAlex**、**arXiv**、**PubMed**、**Semantic Scholar**、**PaperHub** 或三大中文数据库这类摘要覆盖率高的数据源。
