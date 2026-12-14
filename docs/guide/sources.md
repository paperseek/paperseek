# Data sources

PaperSeek searches **11 scholarly databases** across English and Chinese literature. Pick the database that best matches your discipline and literature type before starting a search.

## Source comparison

| Source | Best for | Community key | Online BYOK key | Highlights |
| --- | --- | --- | --- | --- |
| [OpenAlex](https://openalex.org/) | Default cross-disciplinary search & citation networks | Recommended *(free)* | Required | Broad coverage, discipline filters, and forward/backward citation expansion |
| [arXiv](https://arxiv.org/) | Preprints in CS, physics, math, stats, q-bio, econ | None | None | Category filters (`cs.CL`, `stat.ML`, …), full abstracts, and direct PDF links |
| [Crossref](https://www.crossref.org/) | Publisher bibliographic metadata & DOI checks | None | None | Authoritative DOI/journal metadata (abstracts are often omitted by publishers) |
| [Semantic Scholar](https://www.semanticscholar.org/) | Cross-disciplinary scholarly graph | Optional | Required | Strong abstract and identifier coverage (DOI, PMID, arXiv) |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/) | Biomedicine, clinical trials, and life sciences | Optional NCBI key | Required | Indexed biomedical literature with PMIDs and structured abstracts |
| Google Scholar via [Serper](https://serper.dev/) | Broad Google Scholar web results | Serper key required | Required | Useful for grey literature and wide keyword discovery (returns snippets) |
| PaperHub (+ OpenReview) | Top CS conferences (ICLR, ICML, NeurIPS, AAAI, NDSS…) | None | None | Curated PaperHub index widened with accepted OpenReview papers; includes Oral / Spotlight / Poster tags |
| [Web of Science Starter](https://developer.clarivate.com/apis/wos-starter) | Institution-licensed WoS collections | Clarivate key required | Required | Official WoS category filters and database selector (`WOS`, etc.) |
| [Wanfang Data](https://www.wanfangdata.com.cn/) (万方数据) | Chinese journals, theses, and conference papers | Wanfang AppKey required | Required | Broadest Chinese multidisciplinary coverage, queried natively in Chinese |
| [NSSD](https://www.ncpssd.cn/) (国家哲社科期刊库) | Chinese humanities & social sciences journals | None | Not available online | Queried natively in Chinese; titles, subject terms, and abstracts |
| [Chinese Medical Journals](https://www.yiigle.com/) (中华医学期刊库) | Chinese Medical Association journals | None | Not available online | Queried natively in Chinese; clinical & medical titles and abstracts |

### Which edition supplies the keys?

- **Community edition:** Six databases (**arXiv**, **Crossref**, **PaperHub**, **NSSD**, **Chinese Medical Journals**, plus anonymous **OpenAlex**, **PubMed**, and **Semantic Scholar**) work out of the box without any key. Adding a free OpenAlex or NCBI key is recommended for frequent searches so you aren't affected by shared public rate limits.
- **PaperSeek online (`PaperSeek Service`):** Built-in access is provided for supported sources; to search **Web of Science** or **Wanfang Data**, save your own key under **Settings → Model service**.
- **PaperSeek online (`Your own key`):** Configure your own key in **Settings → Data sources** for every key-capable database you use (arXiv, Crossref, and PaperHub need no key).

## Quick guide: picking the right database

- **General or interdisciplinary topic:** Start with **OpenAlex** — broad coverage plus citation expansion.
- **AI / ML / Computer Science:** Choose **PaperHub** when you want peer-reviewed top-conference papers with Oral / Spotlight / Poster filters, or **arXiv** when recent preprints and technical reports matter.
- **Medicine and life sciences:** Use **PubMed** for international literature, or **Chinese Medical Journals** for Chinese clinical journals.
- **Chinese academic literature:** Use **NSSD** for humanities and social sciences (no key needed) or **Wanfang Data** for comprehensive Chinese journals and dissertations.
- **Metadata / DOI verification:** Use **Crossref**.

## How Chinese databases are searched

Whenever you choose **Wanfang Data**, **NSSD**, or **Chinese Medical Journals**, PaperSeek builds the entire search plan, concept groups, and queries in **Chinese academic terminology** — even if you type your research question in English (standard acronyms like `SGLT2` or `COVID-19` stay intact).

Each database uses its native query grammar:

| Database | Query format sent by PaperSeek |
| --- | --- |
| **Wanfang Data** | Wanfang PQ expressions, e.g. `(数字治理 OR 数字化治理) AND 乡村振兴`, adding `标题:`, `关键词:`, or `摘要:` qualifiers only when needed |
| **NSSD** | Chinese terms joined with `AND`, `OR`, and `NOT`, matched across titles, subject terms, and abstracts |
| **Chinese Medical Journals** | 2–4 space-separated Chinese keywords (all terms must match; one core term per concept) |

NSSD and Chinese Medical Journals return bibliographic metadata and abstracts only (no full-text downloading).

## Configuring, testing, and rotating keys

Open **Settings → Data sources** and click **Configure** (or **Add key**) on a source row to enter its API key or contact email, then click **Save**.

> **Note on testing sources:** Clicking **Test connection** inside a source's configuration dialog saves the entered key and options first, then probes the database (if the test fails or you close the dialog afterwards, reopen **Configure** if you want to edit or clear that saved key). Using **Test** or **Test all** in the main table probes your already-saved settings directly.

- **Where to get API keys:**
  - [OpenAlex API key (free)](https://openalex.org/settings/api)
  - [Semantic Scholar API key](https://www.semanticscholar.org/product/api#api-key-form)
  - [NCBI / PubMed API key (free)](https://www.ncbi.nlm.nih.gov/books/NBK25497/)
  - [Serper API key (for Google Scholar)](https://serper.dev/)
  - [Clarivate Web of Science Starter](https://developer.clarivate.com/apis/wos-starter)
  - [Wanfang Data AppKey](https://ai.wfdata.com/skills/api)
- **Multi-key rotation:** **OpenAlex** and **Google Scholar (Serper)** accept multiple keys separated by commas, semicolons, or whitespace — PaperSeek rotates keys automatically across requests.

## Zero-hit retries, rate limits, and network proxies

- **Smart zero-hit retries:** If a search returns zero papers, PaperSeek automatically tries up to two adjusted queries using database feedback (such as PubMed's unrecognized-phrase hints). Each retry is checked by the model to make sure your core concepts and constraints aren't silently dropped; if nothing matches, the run finishes cleanly with an explanation.
- **Shared rate-limit pacing:** All concurrent tasks in a PaperSeek process share per-source pacing and `Retry-After` cooldowns (for example, arXiv is paced to one request every 3 seconds regardless of how many searches are running). If an auxiliary retrieval lane fails mid-run, already-fetched candidates are kept and reported with a warning.
- **Network proxy:** If a database or GitHub ranking-table download is unreachable or IP-throttled on your network, configure an HTTP(S) proxy pool in **Settings → General → Network proxy** (or via `PAPERSEEK_PROXY_URLS`). You can route LLM requests, IP-limited sources, and key-authenticated sources selectively — see [Network proxy configuration](../reference/configuration.md#network-proxy).

## Metadata differences across sources

Coverage varies naturally by database — for example, Crossref and Web of Science Starter records frequently omit abstracts, and Chinese databases rarely assign DOIs (so Unpaywall DOI lookups won't apply to them). When planning to draft a [literature review](reviews.md), favor sources with rich abstract coverage such as **OpenAlex**, **arXiv**, **PubMed**, **Semantic Scholar**, **PaperHub**, **Wanfang**, **NSSD**, or **Chinese Medical Journals**.
