# Explore citation connections

Keyword queries can miss foundational papers that use older terminology or recent follow-up studies framed under a different name. OpenAlex citation expansion maps how papers around your search cite one another so you can follow both directions of a research lineage.

## 1. Enable citation expansion before searching

1. In **Search**, select **OpenAlex** as the data source (citation graph traversal is currently supported on OpenAlex).
2. Open **More options** and confirm **Citation expansion** is turned on (it is enabled by default whenever OpenAlex is selected).
3. Run your search. During stage 3 (**Recall and ranking**), PaperSeek picks top-scoring **seed** papers from initial retrieval and pulls their references and citing works within your chosen search budget.

*(Because citation links are gathered during retrieval, searches run on other databases or with Citation expansion turned off will show an empty citation map.)*

## 2. Open the citation map

You can inspect a search's citation graph in two ways:

- **Inside a review workspace:** Create or open a review from that search, switch to the **Evidence** tab, and set **Evidence view** to **Paper citations**.
- **Direct search URL or integrations:** Navigate to `/runs/<run_id>/citation-map` in the Web UI (where `<run_id>` is the ID in `/runs/<run_id>/results`), or fetch the graph JSON via `GET /api/v1/runs/<run_id>/citation-map` or the MCP `get_citation_graph` tool.

## 3. Reading nodes, shapes, and arrows

Each node is a paper (sized by its reported citation count), and **arrows point from the citing paper to the cited paper** (`A → B` means paper `A` cites paper `B`).

Both color and node shape indicate how each paper entered the map:

| Role | Shape | What it represents | How to use it |
| --- | --- | --- | --- |
| **Seed** | Highlighted circle | High-relevance initial papers selected as starting points for expansion | Anchor points closest to your original question |
| **Reference** *(backward)* | Diamond | Earlier works cited *by* a seed paper | Spot foundational classics, datasets, and baseline methods |
| **Citing** *(forward)* | Triangle | Newer works that *cite* a seed paper | Track recent follow-ups, replications, and competing approaches |
| **Result** | Circle | Other papers in the search results connected within the graph | See how your ranked results cluster around shared literature |

## Tips for dense maps

- **Focus on one seed at a time:** Use the **Seed focus** dropdown to isolate a single seed paper and its immediate references and citing works.
- **Inspect and open records:** Click any node to read its title, authors, year, role, citation count, and direct link to the source record. Drag nodes to untangle overlapping labels — your positions stay put while you zoom or switch seed focus.
- **Switch to Text list:** Toggle **Text list** to browse nodes in a structured list view whenever a graph is dense or you prefer keyboard navigation.

## Scope to keep in mind

The map visualizes the bounded neighborhood collected during your search budget rather than every citation in OpenAlex, and missing DOIs or unindexed reference lists in publisher metadata can leave some links absent. Head back to [Results](results.md) anytime to filter, select, or export your reading list.
