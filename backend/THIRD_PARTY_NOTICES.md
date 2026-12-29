# Third-party notices / 第三方声明

PaperSeek is distributed under the Apache License 2.0. This page identifies direct Python runtime dependencies, bundled interface and documentation assets, adapted designs, and the external data PaperSeek reads at run time. Transitive Python dependencies retain notices in their separately installed distributions.

PaperSeek 使用 Apache License 2.0 发布。本页说明直接 Python 运行依赖、随产品和文档站交付的界面资源、参考改写的设计，以及运行时读取的外部数据。间接 Python 依赖保留各自独立安装包中的声明。

## Runtime dependencies / 运行依赖

| Project | License | PaperSeek usage |
| --- | --- | --- |
| [Alembic](https://github.com/sqlalchemy/alembic) | MIT | Database migrations. |
| [bibtexparser](https://github.com/sciunto-org/python-bibtexparser) | MIT | BibTeX import and LaTeX decoding. |
| [defusedxml](https://github.com/tiran/defusedxml) | PSF | XML safeguards for spreadsheet import. |
| [openpyxl](https://openpyxl.readthedocs.io/) | MIT | Read-only Excel reference import. |
| [cryptography](https://github.com/pyca/cryptography) | Apache-2.0 OR BSD-3-Clause | Authenticated encryption of saved and run credentials. |
| [FastAPI](https://github.com/fastapi/fastapi) | MIT | HTTP API and OpenAPI schema. |
| [httpx](https://github.com/encode/httpx) | BSD-3-Clause | Model and academic-source HTTP clients. |
| [LiteParse](https://github.com/run-llama/liteparse) | Apache-2.0 | Local search-attachment PDF and image parsing (`liteparse==2.26.0`). |
| [PDFium](https://pdfium.googlesource.com/pdfium/) *(via `liteparse` / [`pdfium-binaries`](https://github.com/run-llama/pdfium-binaries))* | BSD-3-Clause / Apache-2.0 (plus embedded library notices; `pdfium-binaries` packaging MIT) | Native PDF rendering and text layout extraction bundled in `liteparse`. |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract), [`tesseract-rs`](https://github.com/cafercangundogdu/tesseract-rs) & [Leptonica](http://www.leptonica.org/) *(via `liteparse`)* | Apache-2.0 (Tesseract), MIT (`tesseract-rs`), BSD-2-Clause (Leptonica) | Native OCR bindings compiled into `liteparse` for scanned documents and images. |
| [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy) | MIT | Database migration support. |
| [Uvicorn](https://github.com/encode/uvicorn) | BSD-3-Clause | ASGI server. |
| [Pydantic](https://github.com/pydantic/pydantic) | [MIT](https://github.com/pydantic/pydantic/blob/main/LICENSE) | Typed configuration, search plans, checkpoints, and search-state contracts. |
| [python-docx](https://github.com/python-openxml/python-docx) | MIT | Basic DOCX review export and pure-Python DOCX attachment fallback. |
| [lxml](https://lxml.de/) | BSD-3-Clause (libxml2/libxslt retain their own notices) | XML serialization used by python-docx. |

These packages are installed as separate Python distributions and retain their own license and copyright notices. Full upstream license texts and copyright notices for `LiteParse`, `PDFium` (including its bundled third-party libraries), `Tesseract OCR`, `tesseract-rs`, and `Leptonica` are also shipped alongside PaperSeek in `THIRD_PARTY_LICENSES/` (and packaged inside `.dist-info/licenses/THIRD_PARTY_LICENSES/` in every built wheel and source archive).

When optional external system tools are installed on the host — [`LibreOffice`](https://www.libreoffice.org/) (MPL-2.0) for converting legacy/presentation Office attachments to PDF, or [`tessdata`](https://github.com/tesseract-ocr/tessdata) (Apache-2.0) language files for OCR — PaperSeek invokes or reads the host installation at runtime and does not bundle `LibreOffice` binaries or `tessdata` model files in its Python packages or container images.

上述项目作为独立 Python 包安装，并保留各自的许可证和版权声明。`LiteParse`、`PDFium`（含其内置依赖库声明）、`Tesseract OCR`、`tesseract-rs` 与 `Leptonica` 的完整许可证文本及版权声明亦随发行包附带于 `THIRD_PARTY_LICENSES/` 目录（构建后的 wheel 与源码包内置于 `.dist-info/licenses/THIRD_PARTY_LICENSES/`）。当宿主机安装了可选的 [`LibreOffice`](https://www.libreoffice.org/)（MPL-2.0，用于传统 Office / 演示文稿转换）或 [`tessdata`](https://github.com/tesseract-ocr/tessdata)（Apache-2.0，OCR 语言数据包）时，PaperSeek 仅在运行时按需调用或读取宿主机环境，不随安装包分发 `LibreOffice` 程序或 `tessdata` 数据文件。

## PaperHub integration / PaperHub 集成

[Yupu-Wang/paper-hub](https://github.com/Yupu-Wang/paper-hub) provides the paper index of top computer-science conferences (titles, abstracts, authors, venue, year, and presentation type) behind the top-conference source and its acceptance labels, published as a manifest and content-addressed shards. PaperSeek integrates this source with the author's permission and reads the published index at runtime.

[Yupu-Wang/paper-hub](https://github.com/Yupu-Wang/paper-hub) 提供计算机顶会论文索引（标题、摘要、作者、会议、年份与报告类型），用作计算机顶会数据源及其录用标签，以 manifest 和内容哈希 shard 形式发布。PaperSeek 经作者同意集成该数据源，并在运行时读取公开索引。

## paper-search-pro / 设计来源

Portions of PaperSeek are adapted from [paper-search-pro](https://github.com/O0000-code/paper-search-pro), Copyright 2026 Bo, licensed under the [Apache License 2.0](https://github.com/O0000-code/paper-search-pro/blob/main/LICENSE.txt): the journal-ranking table parsing and ISSN matching (`paperseek_core/journal_metrics.py`), and the OpenReview acceptance rules and venue labels (`paperseek_core/acceptance.py`, `paperseek_core/sources/openreview.py`). The code was rewritten for PaperSeek; the adapted files say so in their module notes.

PaperSeek 的部分功能参考并改写自 [paper-search-pro](https://github.com/O0000-code/paper-search-pro)（Copyright 2026 Bo，[Apache License 2.0](https://github.com/O0000-code/paper-search-pro/blob/main/LICENSE.txt)）：期刊分区表解析与 ISSN 匹配，以及 OpenReview 录用判定与会议标签。相关代码已为 PaperSeek 重写，并在模块说明中注明来源。

## Runtime data sources / 运行时数据

| Source | What PaperSeek reads | Terms |
| --- | --- | --- |
| [ShowJCR](https://github.com/hitfyd/ShowJCR) | CAS Journal Ranking, JCR quartiles and Impact Factor, and the CCF recommended list, downloaded into the local workspace on first use | ShowJCR is GPL-3.0. PaperSeek bundles none of its code or data. CAS rankings © 中科院文献情报中心, JCR © Clarivate, CCF list © China Computer Federation. |
| [OpenReview](https://openreview.net/) | Public search results for accepted papers | OpenReview terms of use |
| [Wanfang Data](https://www.wanfangdata.com.cn/) | Search API with the user's AppKey | Wanfang API terms |
| [National Social Sciences Database](https://www.ncpssd.cn/) | Public search results: metadata and abstracts | Site terms; full text is not downloaded |
| [Chinese Medical Journals](https://www.yiigle.com/) | Public search results: metadata and abstracts | Site terms; full text is not downloaded |

上述数据在运行时按用户的检索请求读取，PaperSeek 不随产品分发这些数据。ShowJCR 采用 GPL-3.0，PaperSeek 未包含其代码或数据；中科院分区、JCR、CCF 目录的权利分别归中科院文献情报中心、Clarivate 和中国计算机学会所有。

## Community interface assets

The bundled Vue interface uses [Lucide](https://lucide.dev/) icons (ISC), monochrome provider icons from [`@lobehub/icons-static-svg`](https://github.com/lobehub/lobe-icons) (MIT), and self-hosted [Geist / Geist Mono](https://github.com/vercel/geist-font) fonts (SIL Open Font License 1.1). Their license and copyright notices are distributed alongside the static assets in `static/third-party-notices.txt`. The styling follows shadcn/ui conventions; no shadcn/ui or React code is bundled.

## Bundled product interface / 产品界面

| Project | License | Usage |
| --- | --- | --- |
| [Vue](https://github.com/vuejs/core) | MIT | Product interface runtime. |
| [Vue Router](https://github.com/vuejs/router) | MIT | Product navigation. |
| [D3 force](https://github.com/d3/d3-force) | ISC | Citation and bibliometric graph layout. |
| [Lucide](https://github.com/lucide-icons/lucide) | ISC | Interface icons. |
| [@lobehub/icons-static-svg](https://github.com/lobehub/lobe-icons) | MIT | Monochrome provider icons in connection settings. |
| [Geist / Geist Mono](https://github.com/vercel/geist-font) | OFL-1.1 | Self-hosted product fonts. |

Third-party model, search, and sign-in provider marks shown in the interface identify their respective external services only. All trademarks and brand marks remain the property of their respective owners, do not imply endorsement or affiliation, and are excluded from PaperSeek’s Apache-2.0 license.

界面中展示的第三方模型、搜索与登录服务商标志仅用于标识对应的外部服务；相关商标与品牌标志的权利归各自权利人所有，不代表原权利人背书或合作关系，且不适用 PaperSeek 的 Apache-2.0 许可证。

## Documentation site / 文档站

The documentation is a separate Node project. Its assets are not required by the Community Python runtime.

文档站是独立的 Node 项目；这些资源不是 Community Python 运行依赖。

| Project | License | Usage |
| --- | --- | --- |
| [VitePress](https://github.com/vuejs/vitepress) and Vue | MIT | Documentation site and interactive theme. |
| [p5.js](https://github.com/processing/p5.js) | LGPL-2.1 | Homepage canvas illustration. |
| [p5.brush](https://github.com/acamposuribe/p5.brush) | MIT | Homepage brush rendering. |
| [GSAP](https://gsap.com/standard-license/) | GSAP Standard License | Homepage animation. |
| Geist / Geist Mono | OFL-1.1 | Self-hosted documentation fonts. |
| [Noto Sans SC](https://github.com/notofonts/noto-cjk) | OFL-1.1 | Self-hosted Chinese documentation font. |

The Vultr logos in the READMEs and documentation footer are from the [official Vultr media kit](https://del1.vultrobjects.com/documents/vultr-media-kit.zip). They remain the property of their owner and are excluded from PaperSeek’s Apache-2.0 license.

中英文 README 和文档站页脚中的 Vultr 标志取自官方媒体包，权利归原权利人所有，不适用 PaperSeek 的 Apache-2.0 许可证。

## Independent MCP adapter / 独立 MCP 适配器

[The Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk) is used by the separately installed `paperseek-mcp` package under its MIT license.

When changing dependencies, update this inventory and preserve upstream license/copyright files in each delivered distribution. The package metadata and lockfiles record exact versions.
