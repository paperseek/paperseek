# 自有密钥

在 [paperseek.app](https://paperseek.app/) 切换到 **自带密钥** 模式后，你可以自由指定常用的大模型接口，或在当日免费积分用完后继续检索与写综述。该模式下**不消耗任何平台积分**，接口费用和速率配额直接走你自己的服务商账户。

## 三步完成配置

1. 点击左侧栏左下角的账户菜单，将运行模式切换为 **自带密钥**。
2. 打开 **设置 → 模型服务 → 添加连接**，选择模型服务商（内置 DeepSeek、硅基流动、阿里云百炼、OpenAI、Anthropic、OpenRouter 等预设），填入 API Key 并点击 **保存**（各服务商协议选择详见[模型与排序](../guide/models.md)）。
3. 打开 **设置 → 数据源**，为你准备使用的学术数据库点击 **配置** 并保存密钥：
   - **免密钥直用：** **arXiv**、**Crossref** 和 **PaperHub（计算机顶会）** 无需配置数据源密钥即可直接检索。
   - **需填写个人数据源密钥：** 在线自带密钥模式下使用 **OpenAlex**（[免费秒领](https://openalex.org/settings/api)）、**PubMed**（[免费申请 NCBI Key](https://www.ncbi.nlm.nih.gov/books/NBK25497/)）、**Semantic Scholar**、**Google Scholar（Serper）**、**Web of Science** 或**万方数据**时，需填入对应数据库的 Key。

*（提示：大模型 API Key 与学术数据库 Key 分属不同平台——前者用于生成检索式和文献打分，后者用于向对应文献库发起查询。）*

## 仅支持公网可访问的模型地址

由于在线版的请求由 PaperSeek 云端服务器发出，**自带密钥**模式仅支持填写公网可访问的服务商接口地址；`localhost`、`127.0.0.1` 及局域网内网 IP 会被安全策略拦截。如果你希望连接本机 Ollama、vLLM 或校园网/企业内网模型，请安装本地[社区版](../self-hosting/index.md)。

## 相关指南

- [数据与隐私](privacy.md) — 已保存密钥的加密方式及未登录单次临时检索说明。
- [服务与积分](credits.md) — 随时可切回平台托管模型的每日免费积分模式。
