# Literature reviews

**Experimental.** Organize selected papers into an editable thematic outline and generate a section-by-section review draft in which every citation links back to verbatim quotes from the source abstract.

::: warning Scope
Review drafts are synthesized from available abstracts and bibliographic metadata rather than full-text PDFs. Always verify claims and citations against the original full-text papers before using them in academic writing.
:::

## Review workspace tabs

Each review project contains four tabs:

- **Papers:** Selected papers included in the review and their abstract-evidence extraction status.
- **Outline:** Editable sections, comparison dimensions, paragraph plans, supporting paper assignments, and excluded papers with recorded reasons.
- **Draft:** Section prose, citation-style selector, inline editor and section rewriter, version history, and export options.
- **Evidence:** Switch between **Claims in the draft** (each paragraph paired with its verbatim abstract quotes) and **Paper citations** (the source search's citation graph).

Expand the model configuration bar inside the review workspace to inspect or change its writing model whenever no generation job is active.

## 1. Select a source search

Start from a search's **Results** page by selecting 2–256 papers with abstracts and clicking **Create review**, or open **Reviews → New review** in the sidebar and choose any completed search containing at least two papers.

*(On PaperSeek online, creating a review requires signing in so drafts and versions can be stored under your account.)*

## 2. Configure topic, language, and length

In the **Writing** setup step, enter a specific **Review topic**, select **Output language** (English or Chinese), choose a **Writing model**, and pick a **Length** preset:

| Preset | Default sections | Recommended paper count |
| --- | --- | --- |
| **Short** | 1 section | ~8–20 papers |
| **Standard** | 3 sections | ~20–45 papers |
| **Detailed** | 6 sections | ~40–80 papers |
| **Custom** | 1–14 sections | Estimated from total paragraph count |

Expand **More options** to configure **Paragraphs per section** (`Auto` or `1–10`) and target **Paragraph length** (`Auto`, `Concise`, `Extended`, or a custom target of `50–800` English words / `100–1,500` Chinese characters). Sections and paragraphs remain editable after the outline is generated.

## 3. Select papers

Only records that include an abstract can be selected (up to **256 papers** per review). Selecting a focused set of well-matched abstracts generally produces a clearer synthesis than selecting unrelated peripheral records.

- **Auto-select by topic:** Click **Auto-select by topic** to have the writing model evaluate the first **256 papers with usable abstracts** (in search-rank order), select a subset covering distinct subtopics, methods, and study populations, and provide a selection reason for each paper.
  - Auto-selection consumes **0 credits** on PaperSeek Service and can be adjusted manually afterwards (including adding papers ranked beyond the top 256).
  - While auto-selection runs, you can navigate to other modules and return via the **Selecting** / **Ready to confirm** draft entry in the Reviews sidebar (retained in the active browser tab until saved or discarded).
- **Venue filtering:** Each paper displays CAS, JCR, CCF, PKU Core / CSSCI, and conference acceptance badges from the source search. Use the **Journal** filter beside the search input to narrow by tier or class, then click **Select all with abstracts** to select the filtered records.

Click **Generate outline** once paper selection is complete.

## 4. Review and edit the outline

Before drafting prose, PaperSeek extracts verifiable quotes from each abstract and constructs a structured outline:

- **Edit sections and paper assignments:** Modify section titles, writing goals, comparison points, or paragraph plans (each generated paragraph plan assigns up to **10 supporting papers**).
- **Review excluded papers:** Selected papers not placed in the outline appear under **Papers left out of the outline** with an explanation (for example, an abstract lacking empirical findings or outside the review scope). Adding an excluded paper to any section's **Supporting papers** moves it back into the outline.
- **Save or generate draft:** Click **Save outline** to save changes without starting generation, or click **Confirm outline and write** to generate the draft. Navigating away with unsaved outline changes triggers a confirmation dialog.

## 5. Read, verify evidence, and revise

On the **Draft** tab:

- **Citation style:** Toggle **Citation style** between **Numeric `[1]`** and **Author–year** (Harvard format); exports use the currently active style.
- **Edit or rewrite sections:** Click **Edit** to modify paragraph text and supporting abstract quotes directly, or click **Rewrite section** to regenerate a section with custom instructions (such as adding a methodological comparison or condensing length). Prior revisions remain available under **Versions**. *(If the outline is edited later, affected sections display a notice indicating they may need rewriting.)*
- **Omitted and unanchored citations:**
  - If the model omits a planned paper while writing a section, it records an explanation under **Planned papers not cited** at the end of the section. An automated check verifies each explanation against the abstract, flags questionable reasons, and marks any unverified items for manual inspection.
  - Citations that could not be placed next to a specific sentence are listed beneath the paragraph under **Also cited, not placed beside a claim** and preserved in exports.
- **Trace claims to source abstracts:** Open **Evidence → Claims in the draft** to inspect the exact supporting sentences quoted from each source abstract in its original language.

## 6. Export

Export the draft from the **Draft** toolbar in three formats:

- **Markdown (`.md`)** — structured headings, inline citations, and reference list.
- **Word (`.docx`)** — formatted document for collaborative editing and review.
- **BibTeX (`.bib`)** — bibliography entries for cited references.

## Handling interrupted generation

Outline preparation and section drafting save progress incrementally. If an upstream timeout, rate limit, or response-format error interrupts execution, the saved outline and completed sections are preserved:

- When an individual section fails, resolving the model issue and retrying regenerates only missing or failed sections without duplicating the project.
- Reloading the browser reconnects to the saved state without restarting generation.
