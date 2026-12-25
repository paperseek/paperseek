# Reference Verification

Open **Reference Verification** in the Community sidebar to compare titles, authors, publication dates, venues and identifiers against scholarly records.

## Import and preview

- Paste one reference per line. Supported formats include APA, MLA, Chicago, GB/T 7714 and common Vancouver and AMA journal citations. A DOI, arXiv ID or PMID also works on its own.
- Paste BibTeX or upload a TXT, BibTeX, RIS, Excel (.xlsx), CSV or TSV file. Each batch accepts up to 500 entries and 5 MiB.
- Use one row per reference with a citation column or separate title, authors, year, venue and DOI columns. A headerless CSV uses the entire row by default. Select a column for multi-column files or choose a worksheet in Excel. Paste formulas as values first.

Paste these two lines, choose **Preview references**, then expand each entry to review the author and title fields.

```text
LeCun Y, Bengio Y, Hinton G. Deep learning. Nature. 2015;521(7553):436-44. PMID:26017442
arXiv:1706.03762
```

## Read the results

Choose **Start verification**. PaperSeek checks identifiers with Crossref, DataCite, arXiv and PubMed. Title lookups depend on language and publication type and can include OpenAlex, NSSD, Wanfang and Semantic Scholar. Configure keys under **Settings → Data sources** to include Wanfang and Semantic Scholar in verification.

| Result | Next step |
| --- | --- |
| Verified | The supplied information matches. For an identifier alone, only that identifier is verified. Expand the row to see any unconfirmed fields. |
| Needs review | Yellow. Check conflicting fields, incomplete evidence, parsing errors or failed lookups. |
| No match | Red. Completed searches returned no records or only unrelated records. |

The green, yellow and red segments show proportions across the whole batch, including when the list is filtered.

Basic verification sends the cited DOI and DOIs from reliable, unambiguous matches to doi.org. It reuses existing Crossref or DataCite metadata and can read supported publisher pages for missing evidence. Expand a row to see the DOI, its origin and its resolution status. A redirect alone cannot confirm a citation. A failed lookup does not invalidate other evidence. No search service is required.

Records with the same DOI are combined. Expand a result to see the sources and which one supplied the year and pages. A similar title alone cannot link two records.

If you cite 128–152 and only page 128 is available, the result says “First page matches, last page unconfirmed”. A complete range for the same DOI can confirm the end page. A different first page or an explicitly different last page still counts as a discrepancy.

For journal articles, check the year of the assigned issue first. If an article appeared online in 2023 and in an issue in 2024, a citation with a volume, issue or page range should use 2024. Without those details, a documented online year can also match. Expand the record to see both years when they differ. If only the online year is available, it is used. CSV keeps the cited year and adds separate candidate and online years.

Use “et al.” or “等” to indicate an abbreviated author list. A source that flags its own list as truncated leaves authors unconfirmed. With optional model assistance enabled, the selected verification assistant receives difficult citations for field extraction. When a record's title agrees but its authors or venue are written differently, the model also judges whether both wordings name the same people or venue. Fields settled this way are marked **Matched by AI**. Records always come from the sources, never from the model.

Select **Start verification** to save the batch in your workspace. Previewing alone creates no record. Each result is saved as it arrives. The local service continues after you leave, refresh or close the browser. Keep the service running. If it restarts, resume from saved results. Reopen it from **Verification history** to resume, retry or export a CSV summary or JSON evidence. Select **New verification** for a separate batch or **All** to search, rename, export or delete records. See the [HTTP API](../developers/api.md#verification) for automation.

## Optional web checks

Under **Settings → Model service → Verification**, select **Add configuration** to add Tavily, DeepSeek, OpenAI, Exa, Zhipu AI, Brave Search, Serper, SearXNG or a custom endpoint (Tavily, Brave or SearXNG protocol). You can reuse an existing OpenAI or DeepSeek LLM connection on its official endpoint. The key stays in sync. DeepSeek calls `/v1/tools/search` directly. OpenAI uses its native web search tool. A single eligible connection is selected if there is no dedicated search connection. Choose the verification assistant and search connection independently in the verification tab. Change ranking under Search. The writing model has its own tab.

Select **AI assistance** and **Web verification** independently in the preview before starting a batch. Both default to off. Web verification checks only incomplete matches after database verification. The provider receives bibliographic fields, including the DOI, title, authors, journal and year. The provider may charge for calls, including connection tests.

Academic mode keeps results from the supported academic domains. Other links are leads only. PaperSeek examines citation metadata on up to four academic pages and can check discovered DOIs in Crossref. When a DOI remains unresolved, it also checks the publisher on supported academic domains. Search snippets and generated text do not confirm a field. A missing paywalled page or an unavailable service can leave the original verdict unchanged. CSV and JSON exports retain web links and timestamps.

Tavily can supply the journal’s citation block or the publication’s first page. A citation in another article’s bibliography can corroborate fields but leaves the result inconclusive. Retrying inconclusive web checks may incur another search provider charge.
