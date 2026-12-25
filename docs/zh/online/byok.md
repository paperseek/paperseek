# 自有密钥

在 [paperseek.app](https://paperseek.app/) 切换至 **自带密钥** 模式后，可使用个人或团队自有的模型与数据源 API Key 运行任务。该模式下任务**不消耗平台积分**，接口调用费用与速率配额归属用户自有的服务商账户。

## 配置步骤

1. 点击左侧栏左下角的账户菜单（或进入 **设置 → 通用设置 → 服务模式**），将运行模式切换为 **自带密钥**。
2. 进入 **设置 → 模型服务 → 添加连接**，选择模型服务商（内置 DeepSeek、硅基流动、阿里云百炼（千问）、月之暗面（Kimi）、智谱 AI（GLM）、火山方舟（豆包）、OpenAI、Anthropic（Claude）、OpenRouter 等预设），按密钥所属平台确认**中国站 / 国际站**，填写 API Key 并点击 **保存**（双站点与协议说明详见[模型与排序](../guide/models.md)）。
3. 进入 **设置 → 数据源设置**，点击目标数据源右侧的 **配置** 保存密钥：
   - **无需配置密钥**：**arXiv**、**Crossref**、**DataCite**、**PaperHub（计算机顶会）**、**国家哲社科**与**中华医学期刊库**无需数据源密钥即可使用。
   - **需配置自有密钥**：在线自带密钥模式下检索 **OpenAlex**（[免费获取](https://openalex.org/settings/api)）、**PubMed**（[免费获取 NCBI Key](https://www.ncbi.nlm.nih.gov/books/NBK25497/)）、**Semantic Scholar**、**Google Scholar（Serper）**、**Web of Science** 或**万方数据**时，需填写对应平台的 API Key。

::: info 凭据分类说明
语言模型 API Key 与学术数据库 API Key 分属不同平台，前者用于检索式生成与相关性评分，后者用于访问对应的学术文献数据库。
:::

## 公网接口要求

由于在线版请求由 PaperSeek 云端服务器发起，**自带密钥**模式仅接受公网可访问的服务商接口地址；`localhost`、`127.0.0.1` 及私有内网地址会被安全策略拦截。如需连接本机 Ollama、vLLM 或校园网/企业内网模型服务，请部署本地[社区版](../self-hosting/index.md)。

## 相关指南

- [数据与隐私](privacy.md) — 已保存密钥的加密存储机制与未登录单次临时检索说明。
- [服务与积分](credits.md) — 切换回平台托管模型的每日积分模式。
