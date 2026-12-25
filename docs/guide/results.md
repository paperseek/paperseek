# Results and history

Review ranked papers, filter by journal tiers or conference acceptance, access open-access PDF links, and export references to Zotero, EndNote, or tabular files.

## Paper card fields

Each card on the **Results** tab displays the title, authors, publication year, venue, citation count, abstract (when provided by the source), **relevance score** (`0–10`), and a **Why it ranks** explanation summarizing how the paper relates to the research question.

Open the **⋯** menu on any card to **Open record** at the source URL, **Open PDF** when available, or view **Bibliographic details** (DOI, ISSN, volume/issue/pages, keywords, ranking table editions, and open-access license metadata).

::: info Note
Relevance scores measure topical alignment between a paper's title/abstract and your question to help prioritize reading; evaluate study methodology and full-text evidence directly before citing.
:::

## Journal rankings and conference acceptance {#journal-rankings-and-conference-acceptance}

When a search completes, PaperSeek matches four categories of venue metadata (open **Bibliographic details** on a card to inspect editions and matching rules):

- **CAS, JCR, and CCF rankings (via [ShowJCR](https://github.com/hitfyd/ShowJCR)):**
  - **CAS tiers (`CAS Tier 1`–`4` and `Top`)** and **JCR quartiles (`Q1`–`Q4`) + Impact Factor (`IF`)** match by ISSN first, falling back to exact journal title when ISSN is unavailable (indicated in details).
  - **CCF classes (`CCF A`, `B`, `C`)** match recommended computer-science conferences and journals by full venue name or standard abbreviation (such as `NeurIPS`); workshop papers do not receive main-track CCF labels.
- **Chinese core journals (`PKU Core` and `CSSCI`):**
  - Covers **PKU Core** (`北大核心`) and three separate CSSCI lists maintained by PaperSeek: **CSSCI source journals**, **CSSCI source collections** (`集刊`), and **CSSCI Extended** (`扩展版`), matched by Chinese journal title or former title. Shared base names lacking an edition suffix (such as `北京大学学报`) are left unlabeled to prevent ambiguous matches.
- **OpenAlex open impact:**
  - Displays a venue's 2-year mean citedness and h-index reported by OpenAlex alongside JCR `IF`.
- **Conference acceptance (PaperHub & OpenReview):**
  - Displays venue, year, and presentation tier (**Oral**, **Spotlight**, or **Poster**) for accepted main-track papers, NeurIPS Datasets & Benchmarks, and TMLR (excluding workshops and rejected, withdrawn, or under-review submissions).

### Updating or importing ranking tables locally

ShowJCR and PKU Core / CSSCI tables download automatically from GitHub on the first search and are cached on disk (using any configured [network proxy](../reference/configuration.md#network-proxy)).

- Check current editions or refresh tables under **Settings → Data sources → Journal rankings → Update all**.
- **Offline local import:** If GitHub is unreachable, download `FQBJCR2025-UTF8.csv`, `JCR2025-UTF8.csv`, and `CCF2026-UTF8.csv` from [ShowJCR](https://github.com/hitfyd/ShowJCR) and upload them via **Import local file**. Custom PKU Core / CSSCI tables can be imported from UTF-8 `.csv` or `.xlsx` files containing the columns `刊名`, `收录`, and `曾用名`.
- Updated tables apply to subsequent searches; use **Edit and run again** to apply updated labels to an earlier search.

## Open-access PDF lookup (Unpaywall)

When a data source returns a direct PDF link, the card displays a **PDF** badge directly.

To enable automatic lookup of legal open-access copies for other records with a DOI:

1. Open **Settings → Data sources → Open-access links** (or set `PAPERSEEK_UNPAYWALL_EMAIL` in the server environment).
2. Enter and save a **Contact email** — [Unpaywall](https://unpaywall.org) requires an email parameter per request without registration or an API key (leaving the field empty disables lookups).

On subsequent searches, PaperSeek queries Unpaywall by DOI for records lacking a PDF URL: direct PDFs appear as **PDF**, repository or publisher landing pages appear as **Open access**, and **Bibliographic details** record the version type (published, accepted manuscript, or submitted version), host type, and license. PaperSeek stores the URL only and does not download full-text files.

## Filtering, sorting, and selecting papers

Controls above the result list filter and sort the saved results of the current run locally without issuing new requests to external databases:

- **Keyword search:** Filter across titles, authors, and abstracts.
- **Score & Metadata:** Filter by minimum relevance score (`≥ 7`, `≥ 8`, `≥ 9`) or require **Has abstract**, **Has DOI**, or **Has PDF**.
- **Journal & Accepted:** Filter by `CAS Tier 1` / `1–2` / `1–3`, `CAS Top`, `JCR Q1` / `Q1–Q2`, `CCF A` / `A–B` / `A–C`, `PKU Core`, any `CSSCI` list, or conference `Accepted` / `Oral` / `Oral or Spotlight`.
- **Sort order:** Order results **By rank**, **By score**, **By citations**, **By year**, or **By impact factor** (ordered by JCR Impact Factor first, then OpenAlex 2-year mean citedness).
- **Selection:** Select individual cards or click **Select loaded** to select all currently loaded items. Selecting one or more cards opens an action bar to **Export selected** or **Create review** (requires 2–256 selected papers with abstracts). Selections remain active across module switches within the current browser session.

## Exporting results

Use **Export all** in the toolbar (which exports every stored record in the run, not only the currently loaded page) or **Export selected** in the selection bar:

| Format | Target tools | Included fields |
| --- | --- | --- |
| **BibTeX** | Zotero, JabRef, Overleaf / LaTeX | `@article`, `@inproceedings`, or preprint entry types; volume, issue, pages, DOI, ISSN, and conference acceptance in `note` |
| **RIS** | Zotero, EndNote, Mendeley | Standard bibliographic tags with volume/issue/pages and conference acceptance notes |
| **CSV** | Excel, Google Sheets, tabular screening | Flat bibliographic columns, scores, and ranking explanations |
| **JSON** | Scripts and data pipelines | Normalized paper objects including venue-ranking and conference-acceptance metadata |

For Markdown, Word (`.docx`), and BibTeX review exports, see [Literature reviews](reviews.md).

## Managing search history

Searches, bibliometric analyses, reference verifications, and reviews maintain separate history lists in the left sidebar:

- Reopening a saved run displays its stored results and original model/budget parameter snapshot.
- Click **All** beside **Search history** to search questions, **Rename** display titles, **Export**, **Delete** individual completed runs, or **Clear finished** runs in bulk (active runs must finish or be stopped before deletion).
- Community stores history in local SQLite; PaperSeek online stores history under your signed-in account (temporary [signed-out searches](../online/privacy.md#search-without-signing-in) remain in server memory only). For storage details, see [Workspace & history](workspace.md).
