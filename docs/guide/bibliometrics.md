# Bibliometrics

Use **Bibliometrics** to step back from individual abstracts and see the broader shape of a search — publication trends over time, journal tier distributions, leading authors and institutions, keyword topic clusters, and papers linked by shared references.

## Create an analysis

1. Click **Bibliometrics** in the toolbar of any completed search's **Results** page, or select **Bibliometrics → New analysis** in the left sidebar and pick a completed search.
2. Click **Start analysis**.

Creating an analysis requires **no extra LLM calls or database requests** and completes right away. PaperSeek saves an independent snapshot of the **full retrieved and deduplicated candidate corpus** from that search (including any OpenAlex citation-expansion candidates) — a much wider pool than the final LLM-scored top list. Deleting the original search later leaves existing bibliometric analyses intact.

*(If you analyze a legacy search saved before full candidate pools were recorded, the UI notes that the analysis covers the saved final results only; re-running the search captures the full candidate pool.)*

## Five analysis tabs

| Tab | What you can explore |
| --- | --- |
| **Overview** | Total deduplicated papers, AI-scored subset, reported citation coverage, and distribution charts across publication years, venues, document types, authors, institutions, and countries/regions |
| **Venue rankings** | Distribution of papers across **CAS tiers** (and CAS Top), **JCR quartiles**, and **CCF classes**, plus a ranked table of journals and conferences with their JCR Impact Factor |
| **Keyword topics** | Top native keywords or source subject categories by frequency, plus an interactive keyword co-occurrence network |
| **Bibliographic coupling** | Interactive network connecting papers that cite the same references — useful for spotting methodological or topical schools within the corpus |
| **Data quality** | Field-by-field completeness (abstracts, DOIs, years, affiliations, keywords, reference lists) and source scope notes |

### Notes on reading the metrics

- **Venue rankings:** Labels are matched across the entire candidate pool when the analysis is created using your local [ShowJCR tables](results.md#journal-rankings-and-conference-acceptance). If you create an analysis before those tables have been downloaded, download/update them in **Settings → Data sources → Journal rankings** and create the analysis again.
- **Citations, names, and keywords:** Papers without a reported citation count stay marked as unknown rather than zero. Author and institution counts group exact name strings returned by the database (without cross-record author disambiguation), country counts reflect institutional affiliations, and keyword lists indicate whether terms are author keywords or database subject concepts (such as OpenAlex concepts).

## Generating and tuning networks

The **Keyword topics** and **Bibliographic coupling** networks are computed on demand so opening an analysis stays fast:

1. Open either tab, review or adjust the minimum frequency / shared-reference thresholds under **Network parameters**, and click **Generate network**.
2. Once rendered, the parameter panel collapses above the canvas — click **Network parameters** anytime to tweak thresholds and regenerate.
3. Use **Find a node…** to jump to a term or paper, click any node to inspect its connections, and read cluster colors from the legend (colors mark connected components in the filtered graph).

Each network renders up to **300 nodes and 2,000 edges** in a browser Web Worker and caches results per parameter set on the server. If your corpus is very dense and triggers a truncation banner, raise the minimum frequency / shared-reference threshold to focus on stronger links. *(Bibliographic coupling requires reference-list metadata, which OpenAlex provides most consistently.)*

## History and corpus exports

All saved analyses appear under **Analyses** in the left sidebar whenever **Bibliometrics** is active (click **All** to search titles, **Rename**, **Export**, or **Delete**).

Exporting an analysis gives you the **entire retrieved candidate corpus** rather than only the LLM-scored reading list:

- **CSV:** One row per paper across the deduplicated candidate pool.
- **JSON:** Complete compact candidate metadata plus corpus scope and coverage summaries.

> **Keep scope in mind:** Bibliometrics summarizes the bounded candidate pool retrieved by one search query strategy on one database. It is great for mapping a topic quickly and spotting key venues, keywords, and clusters before deeper multi-database bibliometric studies.
