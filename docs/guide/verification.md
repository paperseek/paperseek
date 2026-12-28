# Reference Verification

> **Beta** · Database and journal availability depends on your network. Retry later if NSSD or a publisher times out. A timeout alone cannot establish that a work is missing.

Open **Reference Verification** in the left sidebar to paste a bibliography or upload a reference file, cross-check titles, authors, publication dates, venues, and identifiers (DOI / PMID / arXiv) against scholarly registries, and export auditable verification reports.

## 1. Import and preview references

### Supported inputs

- **Paste raw text or BibTeX:** Enter one reference per line — **APA, MLA, Chicago, GB/T 7714**, and common **Vancouver / AMA** medical journal styles are detected automatically, even when mixed in the same list. You can also paste multi-entry BibTeX directly, or enter standalone **DOIs, arXiv IDs, or PMIDs**.
- **Upload a file:** Click **Upload file** or drag and drop `.txt`, `.bib`, `.ris`, Excel (`.xlsx`), `.csv`, and `.tsv` files up to `5 MiB` (up to **500 references** per batch in Community, or **100 references** per batch on `paperseek.app`).
- **Spreadsheet sheets and columns:**
  - Spreadsheets may contain a single combined citation column or separate columns for **title, authors, year, venue, and DOI** (headerless CSV files use the full row by default).
  - For multi-sheet workbooks or multi-column tables, use the **Sheet** and **Citation column** selectors at the top of the preview card. Paste spreadsheet formulas as values before uploading.

### Quick tryout

Paste the two lines below and click **Preview references**, then click either row to inspect or edit its parsed fields before running verification:

```text
LeCun Y, Bengio Y, Hinton G. Deep learning. Nature. 2015;521(7553):436-44. PMID:26017442
arXiv:1706.03762
```

## 2. Verification workflow and verdicts

Each batch checks up to four references at a time and keeps the original order. After the database checks, web verification runs only for rows that need more evidence. AI assistance and web searches can also run in parallel across rows. Source rate limits still apply.

In Community, choose **Sequential (1)** before starting, resuming, or retrying if you have a low request limit or a local model. Your browser remembers the choice. Both hosted service modes use **Parallel (4)**.

When you click **Start verification**, PaperSeek checks each unique reference through a multi-stage scholarly lookup pipeline:

1. **Identifier lookups:** Checks cited DOIs, arXiv IDs, and PMIDs directly against **Crossref, DataCite, arXiv, and PubMed**.
2. **Language-aware title lookups:** Queries **OpenAlex, NSSD, Wanfang Data, and Semantic Scholar** based on language and publication type (save keys under **Settings → Data sources** to include Wanfang Data and Semantic Scholar).

Every row receives one of three verdicts. The green, yellow, and red progress segments always reflect proportions across the **entire batch**, even while filtering the list:

| Verdict | Color | Meaning and recommended action |
| --- | --- | --- |
| **Verified** | Green | Every supplied field agrees with authoritative bibliographic metadata. When only an identifier was supplied, only that identifier is confirmed; expand the row to inspect unconfirmed fields. |
| **Needs review** | Yellow | One or more fields differ (year, pages, authors, or venue), source metadata is incomplete, citation parsing failed, or an upstream lookup timed out. Expand the row to compare cited fields side by side with source records. |
| **No match** | Red | Completed lookups returned zero records or only unrelated works. Double-check the title, venue, and identifiers against the original source. |

## 3. Bibliographic comparison rules {#bibliographic-comparison-rules}

### Issue year vs. online publication year (Online First)

Journal articles frequently appear online a year before being assigned to a volume and issue:

- **Citations with volume, issue, or page numbers:** PaperSeek checks the **assigned issue year** first. For example, if an article was published online in `2023` and assigned to volume 43(1) in `2024`, citing `2023` alongside the volume/issue flags a year discrepancy (`Needs review`) and displays both **Issue year** and **Published online** in the expanded details.
- **Citations without volume/issue/page details (or online-only records):** A documented online publication year is accepted as a match.
- **CSV export columns:** Exported CSV summaries preserve the cited year while listing `candidate_year` and `online_year` in separate columns.

### Page ranges and same-DOI record merging

- **Cross-source merging by DOI:** Candidate records sharing the exact same DOI are merged automatically; expand a row to see every contributing database and which source supplied the year and page range. Similar titles without a shared DOI are never merged, preventing preprint metadata from mixing with published journal records.
- **First-page-only records:** When you cite `128–152` and a registry only records the starting page `128`, PaperSeek keeps the match valid and notes **“First page matches, last page unconfirmed”** unless another record for the same DOI supplies the full range. A mismatched first page or an explicitly different end page is always flagged.

### DOI resolution and publisher metadata checks

Basic verification resolves both cited DOIs and DOIs discovered on unambiguous candidate matches through `doi.org`, reading structured citation metadata from supported publisher pages when registry fields are incomplete:

- Expand any row with a DOI to view its **origin** (`Cited DOI` vs. `Candidate DOI`), destination link, resolution status, and whether publisher metadata was retrieved.
- **Strict evidentiary boundary:** A successful `doi.org` HTTP redirect alone never marks a citation `Verified` without matching registry or publisher metadata; conversely, a paywall block or publisher timeout never overturns fields already verified by scholarly registries.

### Abbreviated author lists and optional AI assistance

- **Abbreviated authors:** Citations using `et al.` or `等` match abbreviated author prefixes, whereas upstream records that mark their own author list as truncated leave the author field **Unconfirmed**.
- **AI assistance (per-batch opt-in):** Checking **AI assistance** in the preview uses the model selected under **Settings → Model service → Verification** as needed.
  1. Extracting structured fields from unconventional or difficult raw citation strings;
  2. Comparing author names or journal titles when a candidate's title matches but abbreviations, transliterations, or venue spellings differ — fields reconciled this way are explicitly badged **`Matched by AI`**, while reordered or omitted authors remain protected.
  3. Comparing translated titles, transliterated names and journal names after checking the DOI, author list and either volume and issue or pages. The software checks dates, page numbers and identifiers separately.
- **Evidence** comes from scholarly records, journal citation blocks, issue listings and PDF masthead text returned by the search service. Page dates and issue dates are distinct. Another paper’s bibliography alone cannot confirm a DOI.

## 4. Optional web verification

For regional journals, working papers, or recent articles whose full volume/issue/page details are not yet indexed in standard bibliographic APIs, enable **Web verification** to inspect live publisher pages.

### Setting up a search service

Open **Settings → Model service**:

1. Under **Defaults → Verification**, select your preferred **Verification assistant** and **Search service** independently.
2. **Reuse an official OpenAI or DeepSeek LLM connection:** Existing **OpenAI** or **DeepSeek** LLM connections on their official endpoints can be selected directly for web verification without entering a duplicate key (OpenAI uses its native web search tool; DeepSeek calls `/v1/tools/search`).
3. **Add a dedicated search connection:** Under **Model connections → Search**, click **Add connection** to configure **Tavily, Brave Search, Exa, Z.ai / Zhipu AI (GLM), Serper, SearXNG**, or a custom endpoint speaking the Tavily, Brave, or SearXNG protocol.

### Choosing a verification setup {#verification-benchmarks}

**Try Tavily basic first** if Chinese journal references often lack volume, page or publication evidence. In Community or hosted bring-your-own-key mode, add Tavily under **Model connections → Search**, save it, then choose it in **Defaults → Verification → Search service**. Enable **Web verification** for the batch and select **Academic sources only**. For surname prefixes, initials or journal aliases, try **AI assistance** alone first. Managed service options depend on the site.

#### Five references with live sources

On 28 December 2026 the preview environment checked the same three Chinese and two English references with GPT-6 Luna assistance off and on. Each run started with academic databases and DOI lookups. Only unresolved references went to web search. NSSD was unavailable and no Wanfang key was configured.

| Method | AI off | AI on |
| --- | ---: | ---: |
| Baseline | 1/5 | 2/5 |
| Baseline + OpenAI `web_search` | 1/5 | 2/5 |
| Baseline + DeepSeek standalone search | 1/5 | 2/5 |
| Baseline + Tavily `basic` | **3/5** | **4/5** |

**Tavily recovered the most additional correct references in this batch**, two in each setting. A journal citation block supplied missing fields for the chip supply chain paper. A PDF masthead established the issue year for the digital economy paper. AI assistance also resolved the abbreviated names of von Hippel and von Krogh. The paper on innovation ecosystem management had only secondary citations and still needed review.

The denominator includes all five inputs. One lacks independent ground truth, so 4/5 measures the share verified in this batch. Results can change with discipline, page availability and search ranking. The other services added no passes here.

#### Precision and recall with fixed records

**The verifier was conservative in this small check.** For each of the four confirmed records above, we paired the correct citation with a copy containing one altered field (end page, issue, volume or year). Each input was parsed against its fixed record with AI and web search off. Only `verified` counted as a positive.

- **Precision was 3/3**. All three accepted citations were correct. All four altered citations were held back.
- **Recall was 3/4**. One valid citation was missed because the surname prefixes and initials did not align.

The [test inputs and individual outcomes (JSON)](/verification-cases.json) measure field matching given a known candidate. They exclude retrieval failures and are too small to estimate performance across disciplines. For a yellow result, check the unresolved fields against the original publication.

### Scope and evidentiary safeguards

- **Explicit per-batch consent:** Both **AI assistance** and **Web verification** default to off for every new batch. *(On `paperseek.app` under **PaperSeek Service**, a batch uses **1 credit** for basic checks, **2 credits** total with AI assistance, or **3 credits** total with web verification, charging only the difference if upgraded later; see [Service & credits](../online/credits.md).)*
- **Targeted follow-up:** Web verification queries only rows that remain incomplete after database verification, sending the cited DOI, title, authors, venue, and year to the configured search provider.
- **Search scope and corroboration limits:**
  - **Academic sources only** *(default)* requests domain filtering where supported, checks returned URLs against the same list, removes duplicates, and ranks links by DOI, title, and other clues. PaperSeek shows up to eight leads and normally reads up to four candidate pages. It checks publisher metadata, PDF mastheads, and publication records retrieved by DOI.
  - **Targeted searches** normally use one request per citation. In academic mode, supported Zhipu engines, Serper, and SearXNG with a recognized upstream engine can make one additional request if evidence is incomplete and a target site is known. The provider may bill this separately. Batch credits stay the same. Failed searches do not trigger an automatic retry.
  - **All sources**: Non-academic links appear strictly as manual search leads and never confirm bibliographic fields.
  - **Secondary bibliography rule**: Matching a citation inside another paper's reference list can corroborate individual fields, but keeps the row yellow (**Needs review**) until the primary publication record is confirmed.

::: tip Retrying incomplete rows
Clicking **Retry inconclusive and failed** re-runs failed lookups and re-checks inconclusive rows. If **Web verification** remains checked, your external search provider may bill for the additional search calls (on `paperseek.app`, retrying the same batch at the same tier does not deduct extra platform credits).
:::

## 5. Background execution, editing paused rows, and export

- **Persistent background jobs:** Clicking **Start verification** creates a saved batch record and persists each row as soon as it finishes (previewing alone creates no record). Navigating to another module, refreshing the tab, or closing the browser does not interrupt an active server batch.
- **Interactive filtering and review:** Click any of the three summary pills (**Verified**, **Needs review**, **No match**) below the progress bar—or use the filter selector—to isolate rows by outcome. Collapsed yellow rows display an inline discrepancy summary, and **Expand items needing review** opens all rows requiring attention on the current page in one click.
- **Pausing and correcting fields:** Click **Pause** at any time (or expand a failed/pending row while paused), edit misparsed fields such as the title, authors, year, or DOI, and click **Resume** — PaperSeek updates the stored row and verifies the corrected fields without re-running completed rows.
- **Dual-mode BibTeX and evidence export:** Open the **Export** menu to download results for reference managers or auditing:
  - **BibTeX (verified only):** Exports confirmed entries (`Verified` and `Identifier only`) populated with authoritative source metadata, ready for Zotero, JabRef, or LaTeX manuscripts.
  - **BibTeX (all entries):** Exports confirmed entries with authoritative metadata while keeping unconfirmed rows strictly on your cited fields (never adopting unverified candidate metadata) with a `note` tag recording the review status and differing fields.
  - **Export CSV / JSON:** Downloads a tabular CSV summary or a complete JSON evidence bundle containing every lookup status, candidate diff, and timestamped web source. For automated pipelines, see the [HTTP API](../developers/api.md#verification).
