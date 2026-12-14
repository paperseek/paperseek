# Bibliometrics

Use **Bibliometrics** to examine corpus-level distributions and networks for a completed search — publication trends by year, journal tier breakdowns, top authors and institutions, keyword co-occurrence clusters, and bibliographic coupling networks.

## Create an analysis

1. Click **Bibliometrics** in the toolbar of any completed search's **Results** page, or open **Bibliometrics → New analysis** in the left sidebar and select a completed search.
2. Click **Start analysis**.

Creating an analysis performs **no external database requests or LLM calls**. PaperSeek saves an independent metadata snapshot of the **complete retrieved and deduplicated candidate corpus** from that search (including any OpenAlex citation-expansion candidates), which covers a broader set of papers than the final LLM-scored reading list. Deleting the source search later does not affect existing bibliometric analyses.

::: info Note
If an analysis is created from an older search recorded without a full candidate-pool artifact, the interface indicates that the scope is limited to the saved final results. Re-run the search to capture the full candidate pool.
:::

## Five analysis views

| Tab | Contents |
| --- | --- |
| **Overview** | Total deduplicated papers, AI-scored subset count, citation coverage, and distribution charts across publication years, venues, document types, authors, institutions, and countries/regions |
| **Venue rankings** | Paper distributions across **CAS tiers** (and CAS Top), **JCR quartiles**, and **CCF classes**, plus a table of ranked journals and conferences with JCR Impact Factors |
| **Keyword topics** | Frequency ranking of native keywords or source subject categories, paired with an on-demand keyword co-occurrence network |
| **Bibliographic coupling** | On-demand network linking papers that share cited references, highlighting methodological or topical clusters |
| **Data quality** | Field completeness rates (abstracts, DOIs, years, affiliations, keywords, reference lists) and source coverage notes |

### Metric definitions

- **Venue rankings:** Venue labels are matched across the entire candidate corpus at analysis creation time using local [ShowJCR tables](results.md#journal-rankings-and-conference-acceptance). If an analysis was created before those tables were downloaded, update them under **Settings → Data sources → Journal rankings** and create a new analysis from the same search.
- **Citations, names, and keywords:** Missing citation counts are preserved as unknown rather than counted as zero. Author and institution frequencies group exact name strings returned by the database (without cross-record entity disambiguation), country counts reflect institutional affiliations, and keyword views indicate whether terms originate from author keywords or database subject classifications (such as OpenAlex concepts).

## Generating and tuning networks

The **Keyword topics** and **Bibliographic coupling** networks are computed on demand:

1. Select either tab, configure minimum frequency or shared-reference thresholds under **Network parameters**, and click **Generate network**.
2. After computation, the parameter panel collapses above the canvas; click **Network parameters** at any time to adjust thresholds and recompute.
3. Use **Find a node…** to locate specific terms or papers, click a node to inspect its links, and use the group legend to distinguish connected components.

Networks render up to **300 nodes and 2,000 edges** in a browser Web Worker and cache computed graphs per parameter set on the server. When a dense corpus exceeds display limits, increase the minimum frequency or shared-reference threshold to focus on stronger edges. *(Bibliographic coupling relies on reference-list metadata, which OpenAlex supplies most consistently.)*

## History and corpus exports

Saved analyses appear under **Analyses** in the left sidebar when **Bibliometrics** is selected (click **All** to filter titles, **Rename**, **Export**, or **Delete**).

Bibliometric exports output the **entire deduplicated candidate corpus** rather than only the LLM-scored reading list:

- **CSV:** One row per candidate paper across the corpus.
- **JSON:** Compact candidate records together with corpus scope and coverage metadata.

::: info Scope
Bibliometric views summarize the bounded candidate pool retrieved by a single search run on one database. Use them for preliminary field mapping and venue/topic exploration alongside multi-database verification when conducting formal bibliometric studies.
:::
