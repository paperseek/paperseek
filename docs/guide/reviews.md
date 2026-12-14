# Literature reviews

**Experimental.** Organize selected papers into an editable thematic outline and generate a section-by-section review draft where every citation traces back to quoted sentences in the source abstract.

> Review drafts are synthesized from available abstracts and bibliographic metadata rather than full-text PDFs. Always check cited original papers before relying on claims in your own writing.

## How the review workspace is organized

Once created, a review opens with four tabs:

- **Papers:** The papers selected for this review and their extracted evidence status.
- **Outline:** Editable sections, comparison dimensions, paragraph plans, supporting paper assignments, and any excluded papers with reasons.
- **Draft:** Section-by-section prose, citation style switcher, inline section editor / rewriter, version history, and exports.
- **Evidence:** Toggle between **Claims in the draft** (every paragraph paired with its verbatim abstract quotes) and **Paper citations** (the source search's citation map).

You can expand the model selector inside the review page to check or switch its writing model whenever no generation task is running.

## 1. Pick a completed search

Start directly from a search's **Results** page by ticking 2–256 papers with abstracts and clicking **Create review**, or open **Reviews → New review** in the sidebar and pick any completed search with at least two papers.

*(On PaperSeek online, creating a review requires signing in so drafts and versions can be saved to your account.)*

## 2. Set topic, language, and length

In the **Writing** setup step, enter a focused **Review topic** (the question or synthesis angle the review should address), pick **Output language** (English or Chinese), choose a **Writing model**, and select a **Length**:

| Preset | Default sections | Suggested paper count |
| --- | --- | --- |
| **Short** | 1 section | ~8–20 papers |
| **Standard** | 3 sections | ~20–45 papers |
| **Detailed** | 6 sections | ~40–80 papers |
| **Custom** | 1–14 sections | Scaled to your paragraph count |

Open **More options** if you want to customize **Paragraphs per section** (`Auto` or `1–10`) and target **Paragraph length** (`Auto`, `Concise`, `Extended`, or a custom target of `50–800` English words / `100–1,500` Chinese characters). You can still add, remove, or reorder sections and paragraphs after the outline is generated.

## 3. Select papers (manual or auto-select by topic)

Only papers that include an abstract can be selected (up to **256 papers** per review). Quality and topical fit matter more than hitting the maximum — 15–45 relevant abstracts often produce a tighter review than 200 peripheral ones.

- **Auto-select by topic:** Click **Auto-select by topic** to have the writing model screen the first **256 papers with usable abstracts** (in search-rank order), pick a balanced set covering distinct themes, methods, and populations, and explain why each paper was chosen.
  - Auto-selection is free on PaperSeek Service (0 credits) and can still be adjusted manually afterwards — including ticking papers ranked beyond the top 256.
  - While auto-selection runs, you can switch to other modules freely; reopen the **Selecting** / **Ready to confirm** draft in the Reviews sidebar to continue (kept in the current browser tab until saved or discarded).
- **Filter by venue tier:** Each paper displays its CAS, JCR, CCF, PKU Core / CSSCI, and conference acceptance badges from the search. Use the **Journal** filter beside the search box to narrow to high-tier venues, then click **Select all with abstracts** to tick the filtered list in one click.

Click **Generate outline** when your selection is ready.

## 4. Review and edit the outline

Before writing any prose, PaperSeek extracts verifiable quotes from each abstract and builds a section-by-section plan:

- **Inspect structure and paper assignments:** Edit section titles, goals, comparisons, or paragraph ideas. Each generated paragraph plan assigns up to **10 supporting papers**.
- **Check excluded papers:** Any selected papers left out of the outline appear under **Papers left out of the outline** with a reason (for instance, an abstract that contains no empirical findings or falls outside the review topic). To include one anyway, add it to a section's **Supporting papers** — it moves out of the excluded list automatically.
- **Save or start writing:** Click **Save outline** to save edits for later, or click **Confirm outline and write** to generate the draft. (Unsaved outline edits prompt before you navigate away.)

## 5. Read, verify evidence, and revise

On the **Draft** tab:

- **Switch citation format:** Toggle **Citation style** between **Numeric `[1]`** and **Author–year** (Harvard style); exports follow your active choice.
- **Edit or rewrite individual sections:** Click **Edit** to revise text and supporting evidence directly, or **Rewrite section** to give the model a targeted instruction (e.g., *"add a direct methodological comparison"* or *"tighten to two paragraphs"*). Previous drafts remain accessible under **Versions**. *(If you later change the outline, affected sections are badged so you know which ones to rewrite.)*
- **Audit omitted or unplaced citations:**
  - If the model skips a planned paper while drafting a section, it must record a reason under **Planned papers not cited** at the end of that section. An automated evidence check reviews those reasons, flags doubtful ones, and marks any unchecked items for manual review.
  - Citations that couldn't be anchored to a specific sentence are preserved below the paragraph under **Also cited, not placed beside a claim** (and kept in exports).
- **Trace claims to original abstracts:** Open the **Evidence** tab (`Claims in the draft`) to inspect the exact supporting sentences quoted from each source abstract in the abstract's original language.

## 6. Export your draft

Export anytime from the **Draft** toolbar:

- **Markdown (`.md`)** — clean headings, citations, and reference list for Obsidian, Notion, or LaTeX conversion.
- **Word (`.docx`)** — formatted document ready for collaborative editing.
- **BibTeX (`.bib`)** — bibliography entries for every cited reference.

## Recovering from an interrupted task

Outline preparation and section writing save progress incrementally. If a provider timeout, rate limit, or format error interrupts generation, your completed sections and saved outline stay intact:

- If one section fails while others succeed, fixing the model connection and retrying rewrites only the missing or failed sections.
- Reloading the browser reconnects to the saved review state without restarting generation.
