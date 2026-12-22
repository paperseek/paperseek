# Source Selection Reference

Use this guide to pick the best PaperSeek data source and flags for a research question.

## Source overview

| Source (`--source`) | Best for | Key requirement | Notes |
| --- | --- | --- | --- |
| `openalex` | Default cross-disciplinary discovery | Recommended (free) | Broad coverage, citation counts, and forward/backward citation expansion |
| `arxiv` | Preprints in CS, physics, math, stats, q-bio, econ | None | Includes abstracts, arXiv categories (`--field-id`), and direct PDF links |
| `semanticscholar` | Cross-disciplinary scholarly graph & identifiers | Optional (recommended) | Good abstract, DOI/PMID/arXiv ID, and citation coverage |
| `pubmed` | Medicine, clinical research, and life sciences | Optional NCBI key | Indexed biomedical journals with PMIDs and abstracts |
| `googlescholar` | Broad Google Scholar snippets via Serper | `PAPERSEEK_GOOGLE_SCHOLAR_API_KEY` | Good for grey literature and broad keyword discovery; snippets rather than full abstracts |
| `paperhub` | Top CS conferences (ICLR, ICML, NeurIPS, AAAI, NDSS…) | None | Combines PaperHub's curated index with accepted OpenReview papers and Oral/Spotlight/Poster tags |
| `crossref` | DOI lookup and publisher bibliographic metadata | None | Comprehensive DOI registry; abstracts are frequently omitted by publishers |
| `datacite` | Research datasets, software, reports and papers with DOIs | None | Search metadata with plain keywords; not limited to articles |
| `wos` | Institution-licensed Web of Science Starter search | `PAPERSEEK_WOS_API_KEY` | Curated citation index metadata (`--wos-db`, default `WOS`) |
| `wanfang` | Chinese journals, theses, and conference proceedings | `PAPERSEEK_WANFANG_API_KEY` | Searched natively in Chinese |
| `nssd` | Chinese humanities & social sciences journals (国家哲社科) | None | Searched natively in Chinese; titles, subjects, and abstracts |
| `yiigle` | Chinese Medical Association journals (中华医学期刊库) | None | Searched natively in Chinese; clinical & medical titles and abstracts |

## Quick routing rules

- **General or interdisciplinary topic:** Start with `--source openalex`.
- **CS / ML / AI papers:** Use `--source paperhub` for accepted top-conference papers (with Oral/Spotlight/Poster labels), or `--source arxiv` when preprints and recent technical reports matter.
- **Biomedicine & clinical questions:** Use `--source pubmed` for international literature, or `--source yiigle` for Chinese medical journals.
- **Chinese-language literature:** Use `--source wanfang` (broadest coverage across disciplines, requires AppKey), `--source nssd` (Chinese humanities & social sciences, no key), or `--source yiigle` (Chinese medicine, no key).
- **Bibliographic / DOI verification:** Use `--source crossref`.
- **Google Scholar / WoS:** Use `--source googlescholar` or `--source wos` when the user asks for them and has configured the corresponding API key.

## Citation expansion (`openalex` only)

When `--source openalex` is selected, citation expansion follows references and citing papers from high-scoring seed papers before final ranking.

- Keep it enabled (the default on OpenAlex) when exploring related work or worried that keyword queries might miss foundational papers.
- Disable it for quick smoke checks or tight rate-limit budgets:

```bash
paperseek search "QUESTION" --source openalex --no-citation-enabled
```

## Query & field tips

- Pass natural-language questions in either English or Chinese — PaperSeek generates source-appropriate queries automatically (and always queries `wanfang`, `nssd`, and `yiigle` in Chinese).
- Keep questions focused on the core subject, relationship, and method rather than pasting multi-page text.
- Apply field restrictions sparingly, since strict categories can filter out interdisciplinary papers:
  - For `openalex`, `arxiv`, and `wos`, pass repeatable `--field-id` values (e.g., `--source arxiv --field-id cs.CL`).
  - For all other sources, pass `--field-hint "topic area"`.
  - Always spell out `--field-id` or `--field-hint` (avoid the ambiguous prefix `--field`).

## Summarizing results

When presenting results to the user, include:

- Data source, selected query / iteration count, and total returned papers;
- Top papers with title, authors, venue, year, and DOI or source URL;
- Relevance score and ranking explanation;
- Venue badges when present (CAS tier / Top, JCR quartile & Impact Factor, CCF class, PKU Core / CSSCI, or conference Oral / Spotlight / Poster);
- Only metadata actually present in the JSON output (leave missing fields blank rather than guessing).
