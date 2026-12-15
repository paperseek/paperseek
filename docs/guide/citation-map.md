# Explore citation connections

Keyword queries alone can miss foundational studies that use earlier terminology or recent follow-up papers framed around different terms. OpenAlex citation expansion retrieves reference and citation links around high-scoring papers and renders them as an interactive citation map.

## 1. Enable citation expansion before searching

1. In **Search**, select **OpenAlex** as the data source (citation graph expansion is currently supported on OpenAlex).
2. Expand **More options** and confirm **Citation expansion** is enabled (active by default when OpenAlex is selected).
3. Submit the search. During stage 3 (**Recall and ranking**), PaperSeek selects top-scoring **seed** papers from initial retrieval and fetches their references and citing works within the configured search budget.

::: info Note
Citation links are collected during search execution. Searches executed on other databases or with Citation expansion disabled do not contain citation-graph data.
:::

## 2. Open the citation map

You can access a search's citation graph through two paths:

- **Review workspace:** Open or create a review from the search, select the **Evidence** tab, and set **Evidence view** to **Paper citations**.
- **Direct URL or API / MCP:** Open `/runs/<run_id>/citation-map` in the Web UI (replacing `results` in `/runs/<run_id>/results`), or retrieve the graph data via `GET /api/v1/runs/<run_id>/citation-map` or the MCP `get_citation_graph` tool.

## 3. Node roles, shapes, and edge direction

Each node represents a paper (scaled by reported citation count), and **directed arrows point from the citing paper to the cited paper** (`A → B` indicates that paper `A` cites paper `B`).

Both color and node geometry indicate how a paper entered the graph:

| Role | Shape | Definition | Research use |
| --- | --- | --- | --- |
| **Seed** | Highlighted circle | High-relevance initial papers selected for citation traversal | Core anchor papers directly matching the question |
| **Reference** *(backward)* | Diamond | Earlier works cited by a seed paper | Identify foundational literature, datasets, and baseline methods |
| **Citing** *(forward)* | Triangle | Subsequent works that cite a seed paper | Track follow-up studies, replications, and recent extensions |
| **Result** | Circle | Other ranked search results connected within the graph | Observe how retrieved papers cluster around shared citations |

## Graph navigation controls

- **Seed focus:** Select an individual seed paper in the **Seed focus** selector to isolate its direct references and citing papers.
- **Node details and positioning:** Click any node to view its title, authors, year, role, citation count, and source record URL. Dragged node positions are preserved across zoom adjustments and seed-focus switches.
- **Text list view:** Toggle **Text list** to inspect graph nodes in a structured list layout when working with dense networks or keyboard navigation.

## Coverage considerations

The citation map represents the bounded citation neighborhood retrieved within the run's search budget rather than the entire OpenAlex citation graph, and unindexed publisher reference lists or missing identifiers can omit some citation edges. Return to [Results](results.md) to filter, select, or export the full reading list.
