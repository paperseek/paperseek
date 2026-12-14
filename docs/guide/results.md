# Results and history

Screen your ranked reading list, filter by journal tiers or conference acceptance, follow open-access PDF links, and export references directly into Zotero, EndNote, or spreadsheets.

## Reading a paper card

Each card on the **Results** tab displays the title, authors, publication year, venue, citation count, abstract (when supplied by the source), **relevance score** (out of 10), and a concise **Why it ranks** explanation describing how the paper connects to your question.

Click the **⋯** menu on any card to **Open record** at the source, **Open PDF** when available, or inspect full **Bibliographic details** (DOI, ISSN, volume/issue/pages, keywords, ranking editions, and open-access license info).

> Relevance scores measure how closely a paper's title and abstract address **your specific question** — use them to prioritize what to read first, then evaluate study design and full-text evidence directly.

## Journal rankings and conference acceptance {#journal-rankings-and-conference-acceptance}

When a search finishes, PaperSeek enriches results with four kinds of venue indicators (open **Bibliographic details** on a card to see editions and matching method):

- **CAS, JCR, and CCF rankings (via [ShowJCR](https://github.com/hitfyd/ShowJCR)):**
  - **CAS tiers (`CAS Tier 1`–`4` and `Top`)** and **JCR quartiles (`Q1`–`Q4`) + Impact Factor (`IF`)** are matched by ISSN first, falling back to exact journal title when ISSN is absent (noted in details).
  - **CCF classes (`CCF A`, `B`, `C`)** match recommended computer-science conferences and journals by full venue name or standard abbreviation (such as `NeurIPS`); workshop papers are excluded from main CCF classes.
- **Chinese core journals (`PKU Core` and `CSSCI`):**
  - Covers **PKU Core** (`北大核心`) and three separate CSSCI lists maintained by PaperSeek: **CSSCI source journals**, **CSSCI source collections** (`集刊`), and **CSSCI Extended** (`扩展版`), matched by Chinese journal title or former title (ambiguous bare names shared across editions, such as `北京大学学报` without its series suffix, are left unlabeled to avoid false matches).
- **OpenAlex open impact:**
  - Reports a venue's 2-year mean citedness and h-index directly from OpenAlex (shown alongside JCR `IF` as an open metric).
- **Conference acceptance (PaperHub & OpenReview):**
  - Labels venue, year, and presentation tier (**Oral**, **Spotlight**, or **Poster**) for accepted main-track papers, NeurIPS Datasets & Benchmarks, and TMLR (excluding workshops and rejected, withdrawn, or under-review submissions).

### Updating or importing ranking tables offline

The ShowJCR and PKU Core / CSSCI tables download automatically from GitHub on your first search and are cached locally (honoring any configured [network proxy](../reference/configuration.md#network-proxy)).

- Check table editions or trigger a refresh anytime under **Settings → Data sources → Journal rankings → Update all**.
- **If your machine cannot reach GitHub:** Download `FQBJCR2025-UTF8.csv`, `JCR2025-UTF8.csv`, and `CCF2026-UTF8.csv` from [ShowJCR](https://github.com/hitfyd/ShowJCR) and upload them via **Import local file**. Custom PKU Core / CSSCI tables can also be imported from UTF-8 `.csv` or `.xlsx` with columns `刊名`, `收录`, and `曾用名`.
- Updated tables apply to newly executed searches (re-run an older search if you want it labeled with newly imported tables).

## Open-access PDF lookup (Unpaywall)

Whenever a data source provides a direct PDF URL, the card displays a **PDF** badge right away.

To automatically find legal open-access copies for other papers with a DOI:

1. Open **Settings → Data sources → Open-access links** (or set `PAPERSEEK_UNPAYWALL_EMAIL` in your deployment environment).
2. Save a **Contact email** — [Unpaywall](https://unpaywall.org) requires an email address in API requests, with no registration or API key needed (leave it blank to disable lookups).

On subsequent searches, PaperSeek queries Unpaywall for DOI records that lack a PDF link: direct PDFs appear as **PDF**, repository/publisher landing pages appear as **Open access**, and **Bibliographic details** record the version (published, accepted manuscript, or preprint), host type, and license. PaperSeek stores the link only and never downloads full texts in bulk.

## Filtering, sorting, and selecting papers

All search and filter controls above the paper list refine the saved results of the current run instantly without querying external databases again:

- **Text filter:** Search across titles, authors, and abstracts.
- **Score & Metadata:** Filter by minimum score (`≥ 7`, `≥ 8`, `≥ 9`) or require **Has abstract**, **Has DOI**, or **Has PDF**.
- **Journal & Accepted:** Narrow to `CAS Tier 1` / `1–2` / `1–3`, `CAS Top`, `JCR Q1` / `Q1–Q2`, `CCF A` / `A–B` / `A–C`, `PKU Core`, any `CSSCI` list, or conference `Accepted` / `Oral` / `Oral or Spotlight`.
- **Sort order:** Sort **By rank**, **By score**, **By citations**, **By year**, or **By impact factor** (sorts by JCR Impact Factor first, then OpenAlex 2-year mean citedness).
- **Selection:** Tick individual cards or use **Select loaded** to select the currently loaded page. When 1 or more papers are ticked, a floating action bar lets you **Export selected** or **Create review** (requires 2–256 selected papers with abstracts). Selections stay intact while you switch tabs during the current browser session.

## Exporting to reference managers and spreadsheets

Use **Export all** in the top toolbar (exports every stored result in the run, not just the currently loaded page) or **Export selected** in the selection bar:

| Format | Best for | Included metadata |
| --- | --- | --- |
| **BibTeX** | Zotero, JabRef, Overleaf / LaTeX | Typed `@article`, `@inproceedings`, or preprint entries; volume, issue, pages, DOI, ISSN, and conference acceptance in `note` |
| **RIS** | Zotero, EndNote, Mendeley | Standard reference tags with publication details and conference acceptance notes |
| **CSV** | Excel, Google Sheets, manual screening | Tabular metadata, scores, and ranking explanations |
| **JSON** | Custom scripts and pipelines | Full normalized paper objects, including venue-ranking and conference-acceptance badges |

*(For exporting finished literature reviews as Markdown, Word `.docx`, or BibTeX, see [Literature reviews](reviews.md).)*

## Managing history

Search runs, bibliometric analyses, and reviews each keep their own history list in the left sidebar:

- Reopening a past search always displays its original results and the exact model/budget snapshot it ran with.
- Click **All** next to **Search history** to search past questions, **Rename** display titles, **Export**, **Delete** individual finished runs, or **Clear finished** runs in bulk (active runs must finish or be stopped before deletion).
- In Community, history lives in your local SQLite database; online, it belongs to your signed-in account (one-off [anonymous searches](../online/privacy.md#search-without-signing-in) are held in temporary memory only). For full details on storage and backups, see [Workspace & history](workspace.md).
