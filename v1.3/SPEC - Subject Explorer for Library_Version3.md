# SPEC.md — Subject Explorer for Library of Congress "Free to Use and Reuse"

## 1. System purpose and scope

Traditional catalog search answers the question, "Find items about X." This project addresses a different problem: helping users discover subjects and connections when they may not know the appropriate search terms.

The Subject Explorer uses metadata from the Library of Congress (LOC) "Free to Use and Reuse" collection to create an interactive subject-discovery system.

There are 100 sets on the LOC Free to Use Collection Website. My tool has 1000 searchable topics for Kid Mode and 4,380 searchable terms for Adult Mode. 

**System inputs:**
- A topic or subject phrase.
- Two topics when exploring a path between subjects.
- Boolean search terms using AND, OR, and NOT.
- Optional minimum and maximum item-count filters.
- A selected interface mode: Adult Mode or Kids Mode.

**System outputs:**
- Related subjects ranked by their overlap with the query.
- Catalog items supporting subject relationships.
- Paths connecting two subjects through intermediate subjects.
- Filtered catalog records and record details.
- Representative images from the collection when preview images are available.

### Exploration methods

The system provides three main ways to explore the collection:

1. **Topic exploration:** Search for a subject and discover related subjects, ranked by shared-item relationships.
2. **Path exploration:** Select two subjects and find a connecting chain of subjects using graph traversal.
3. **Catalog exploration:** Search and filter records using Boolean terms, item-count limits, and record details.

Additional features include random-topic discovery, representative collection images, and Adult and Kids interface modes.

Kids Mode applies a vocabulary-based filter to record text. It can hide selected terms and provide context notices for other selected terms.

**Scope:** The project uses one curated collection containing 2,610 metadata records. It is a discovery prototype, not a replacement for the Library of Congress catalog. Its results describe relationships within this particular sample, not the Library's holdings as a whole.

---

## 2. Data contract

### 2.1 Source

| Attribute | Description |
|---|---|
| Dataset | Free to Use and Reuse Data Package, LC Labs (with AVP) |
| Source URL | https://data.labs.loc.gov/free-to-use/ |
| File | `metadata.jsonl` |
| Dataset documentation | README v1.2 (2024-04-17) |
| Dataset page update date | 2024-03-22 |
| Records | 2,610 |
| Access | Direct download; no API key required |
| Format | JSON Lines, one JSON record per line |

The application loads a local copy of the dataset. The dataset is a snapshot and may not reflect changes to the live collection.

### 2.2 Fields used

| Field | Use |
|---|---|
| `Subject_headings` | Primary source of controlled subject headings and graph nodes |
| `Subjects` | Additional subject terms and graph nodes |
| `Medium` | Format stoplist generation |
| `Original_format` | Format stoplist generation |
| `Type_of_resource` | Format stoplist generation |
| `Genre` | Format stoplist generation |
| `Title` | Record display and Kids Mode filtering |
| `Description` | Record display and Kids Mode filtering |
| `Notes` | Kids Mode filtering |
| `Preview_url` | Representative image selection |
| `Digitized` | Representative record selection |
| `Id` | Record identification, where used |
| `Url` | Link back to the LOC catalog |

The subject graph uses both `Subject_headings` and `Subjects`. Format-related fields are used to identify terms that should generally not be treated as subjects.

Kids Mode examines text from `Title`, `Description`, `Notes`, `Subject_headings`, and `Subjects`.

### 2.3 Cleaning and transformation

Subject-heading processing is implemented through `segments()` and normalization through `canon()`. Format filtering is implemented through `build_stoplist()`.

1. **Split subject headings.** Headings are split on `--`. Each resulting segment can become an individual graph node.

2. **Normalize text.** Text is lowercased, punctuation is normalized, and noun forms are lemmatized where possible. This allows common plural and singular forms to match.

3. **Remove dates.** Pure date segments such as `1837-1908` are removed. Life dates following a person's name are removed, while dates that distinguish a subject, such as `world war, 1914-1918`, are retained.

4. **Handle punctuation.** Leading and trailing spaces and commas are stripped. A trailing period is preserved where it distinguishes a heading, such as `united states.`

5. **Remove generic geographic roots.** A leading `united states` is removed when subdivisions follow. For example, `united states--maine--portland` produces `maine` and `portland`. The standalone subject `united states` is retained.

6. **Remove junk values.** Segments containing no letters and two-letter area codes such as `n-us` are excluded.

7. **Build a format stoplist.** The first segment of values in `Medium`, `Original_format`, `Type_of_resource`, and `Genre` is treated as a format description rather than a topic. Hand-added exclusions include `color`, `hand-colored`, and `lantern slides`. An allowlist can preserve terms that would otherwise be removed, such as `ethnography`.

   The stoplist is a heuristic. It can remove genuine topics or allow format descriptions through.

8. **Construct graph relationships.** Two subjects are connected if at least one catalog record contains both. The co-occurrence count records how many distinct catalog items support that connection.

### 2.4 Assumptions

- Equal normalized subject strings represent the same topic. This is only approximately true because catalog terminology can contain near-duplicates and related but distinct headings.
- Terms appearing in format fields are generally descriptions of physical or digital formats rather than subjects.
- Two subjects appearing on the same record are treated as related. However, records may be grouped for curatorial reasons that do not indicate a strong semantic relationship.
- A subject's frequency is the number of distinct records containing it, not the number of times its text appears in the metadata.

### 2.5 Measured dataset characteristics

The following measurements come from an earlier v2 analysis run, before later junk-value and name-date patches. They are historical measurements and should not be interpreted as freshly verified statistics for the current application.

| Measurement | Earlier v2 result |
|---|---:|
| Subject nodes | 4,539 |
| Edges | 32,980 |
| Largest connected component | 4,331 nodes |
| Nodes in largest component | 95% |
| Nodes appearing on only one item | 3,148 (69%) |
| Items with no usable node | 245 (9.4%) |
| Graph construction time | 0.20 seconds |

High-frequency subjects included `united states`, `america`, `american`, `washington (d.c.)`, `new york (state)`, `women`, `new york`, `world war`, and `history`.

These values are included to describe the earlier dataset analysis, not as a performance guarantee.

---

## 3. Data structures and algorithm decisions

### 3.1 Subject graph

The main data structure is an undirected weighted graph implemented by the `SubjectGraph` class.

The graph uses dictionaries and sets to represent relationships:

- `item_nodes` stores the subject nodes associated with each catalog record.
- `items_by_node` maps each subject to the set of record indices containing it.
- `freq` stores the number of records containing each subject.
- `co` stores co-occurrence counts for pairs of subjects.
- `_adj` caches adjacency information for graph traversal.
- `display` stores representative original spellings for normalized subjects.

This representation supports subject lookup, frequency calculations, overlap comparisons, and multi-hop path exploration.

### 3.2 Edge weights

The graph is undirected, but path costs are direction-sensitive because the cost of entering a subject depends on that subject's frequency.

The cost of moving from subject \(a\) to subject \(b\) is:

\[
cost(a \rightarrow b) =
(1 - Jaccard(a,b)) + \lambda \ln(freq(b))
\]

Where:

- \(Jaccard(a,b)\) measures the overlap between the records containing subjects \(a\) and \(b\).
- \(freq(b)\) is the number of records containing subject \(b\).
- \(\lambda\) controls the strength of the penalty for entering common subjects.
- The current implementation uses `LAM = 1.0`.

Jaccard similarity is calculated as:

\[
Jaccard(a,b) =
\frac{|items(a)\cap items(b)|}
{|items(a)\cup items(b)|}
\]

The first part of the cost penalizes weak overlap. The second part penalizes frequently occurring subjects, which are more likely to act as generic hubs.

All edge costs are nonnegative, satisfying the key requirement for Dijkstra's algorithm.

### 3.3 Algorithm choice: Dijkstra's shortest-path algorithm

The system uses Dijkstra's algorithm to find the minimum-total-cost path between two connected subject nodes.

A path can contain multiple intermediate subjects. Each transition is evaluated using the weighted cost described above.

This is different from simply finding the path with the fewest edges. A path with more hops can be preferable if its individual connections have stronger overlap and avoid overly generic subjects.

### 3.4 Alternatives considered

| Approach | Advantages | Limitations |
|---|---|---|
| Flat dictionary of subjects and co-occurring subjects | Simple and efficient for one-hop lookup | Does not naturally support multi-hop path queries |
| Breadth-first search (BFS) | Finds paths with the fewest edges in an unweighted graph; \(O(V+E)\) | Does not distinguish strong and weak relationships |
| BFS with hub nodes removed | Prevents paths from using selected hubs as intermediate nodes | Can make some pairs unreachable; hard removal treats all remaining edges equally |
| Enumerating all paths up to length \(L\) | Allows direct comparison of candidate path costs | Can grow exponentially with path length |
| Weighted graph with Dijkstra | Finds minimum-cost paths while accounting for overlap and hub frequency | Requires nonnegative weights and more computation than simple BFS |

The chosen Dijkstra implementation has a typical priority-queue complexity of:

\[
O((V+E)\log V)
\]

where \(V\) is the number of graph nodes and \(E\) is the number of edges.

The BFS alternative has complexity:

\[
O(V+E)
\]

Enumerating paths to a maximum length \(L\) can require approximately \(O(d^L)\) exploration for average branching factor \(d\), before accounting for repeated paths and graph-specific structure.

### 3.5 Graph construction and query complexity

Graph construction examines the subjects associated with each record and creates co-occurrence relationships between subject pairs.

If record \(i\) contains \(k_i\) unique subjects, pair generation requires work proportional to \(k_i^2\).

Therefore, a simplified graph-build complexity is:

\[
O\left(\sum_i k_i^2\right)
\]

Neighbor queries operate on the records associated with matched subjects and compare their overlap. The implementation's work depends on the number of matched subjects and the records associated with them.

The graph is particularly important for multi-hop path exploration. A one-hop related-topic query can be answered using subject-to-record mappings without requiring a shortest-path algorithm.

### 3.6 Why the graph matters

The graph is most important for path exploration.

Two subjects that never appear together on the same catalog record cannot be connected directly. They may still be connected through intermediate subjects that share records with each other.

For related-topic exploration, the important design decision is the similarity ranking rather than graph traversal itself.

Raw co-occurrence counts tend to prioritize common subjects. Jaccard similarity can surface more specific relationships by accounting for how frequently each subject appears across the collection.

For example, earlier v2 analysis of `horses` showed generic results such as `united states` and `america` near the top when ranked by raw counts, while Jaccard ranking surfaced more specific associations such as `montana` and `merry-go-rounds`.

### 3.7 Earlier algorithm comparison

An earlier v2 experiment compared BFS, hub-pruned BFS, and Dijkstra over 300 randomly selected pairs from the giant component using random seed 0.

| Method | Average hops | Paths with hub as interior node |
|---|---:|---:|
| BFS, hubs allowed | 2.73 | 80% |
| BFS, hubs pruned | 3.52 | 0% |
| Dijkstra, LAM = 0 | 2.73 | 73% |
| Dijkstra, LAM = 0.25 | 2.82 | 60% |
| Dijkstra, LAM = 0.5 | 3.01 | 48% |
| Dijkstra, LAM = 1.0 | 3.21 | 37% |

At LAM = 0 versus LAM = 1.0, 110 of the 300 pairs used a hub at LAM = 0 but did not use one at LAM = 1.0.

These measurements illustrate that increasing the hub penalty reduces the use of generic subjects as intermediate nodes.

However, this experiment does not prove that Dijkstra always produces more meaningful paths than hub-pruned BFS. Hub-pruned BFS eliminates hub routing by construction, while Dijkstra applies a softer penalty and can still use a hub when the alternative is more expensive.

Earlier analysis also found that some paths between unrelated subjects can be semantically weak, even when they are mathematically optimal under the cost function.

The algorithm therefore optimizes a defined numerical objective, not human judgments of semantic relevance.

### 3.8 Choice of LAM

The current implementation uses:

\[
\lambda = 1.0
\]

This value penalizes entry into common subjects while still allowing those subjects to participate in paths when their connections are sufficiently useful.

The earlier parameter sweep provides evidence of how changing LAM affects path length and hub use. It does not establish that 1.0 is universally optimal. The value is a design choice for this discovery prototype rather than a learned or externally validated parameter.

---

## 4. Falsification criteria

The central correctness claim is:

**If `SubjectGraph.dijkstra()` returns a path whose total cost is higher than the minimum-cost path found by exhaustive search on a graph small enough to enumerate, or if a returned edge is not supported by at least one catalog item containing both subjects, then the path contract is broken.**

Additional checkable properties include:

- No stoplisted term should appear in the graph's subject nodes.
- Every graph edge should be supported by at least one record containing both endpoint subjects.
- A co-occurrence count should equal the number of records containing both subjects.
- Neighbor results should respect the minimum shared-item threshold.
- A query's matched subject nodes should not appear as their own related-topic results.

These properties provide ways to detect errors in graph construction, subject filtering, and pathfinding.

---

## 5. Guarantees and limitations

### 5.1 Behaviors covered by the current pytest suite

The current test suite contains 12 passing tests.

The tests cover:

- Plural normalization through `canon()`.
- Subject-heading splitting.
- Removal of date segments.
- Frequency counts based on distinct catalog records.
- Co-occurrence counts for shared subjects.
- Topic matching.
- Empty-query behavior.
- Dijkstra behavior for connected nodes.
- Dijkstra behavior for disconnected nodes.
- Dijkstra selects the lowest-total-cost path rather than simply the path with the fewest edges.
- Kids Mode filtering and context notices.
- Representative-record selection when preview images are available.

These tests establish expected behavior for the covered examples and fixtures. They do not establish that every possible metadata record or user query has been tested.

### 5.2 Additional algorithm evidence

Earlier development stages included comparisons between Dijkstra and BFS.

The distinction is important:

- BFS finds a path with the fewest edges when edges are treated as unweighted.
- Dijkstra finds a path with the lowest total edge cost when edge weights are nonnegative.

The algorithm comparison and parameter sweep in Section 3 provide additional design evidence. They should not be confused with the 11 tests currently reported by pytest.

### 5.3 Limitations and non-guarantees

**Semantic quality of paths.** A minimum-cost path is not necessarily a meaningful explanation. The algorithm optimizes the chosen mathematical cost function, not human semantic judgments.

**Coverage.** Some subjects occur on only one record and therefore have no useful related-topic results at a minimum-overlap threshold. Sparse subjects may return no neighbors.

**Duplicate and near-duplicate subjects.** Subjects such as `united states`, `america`, and `american`, or `new york` and `new york (state)`, remain separate graph nodes. Their relationships are not merged automatically.

**Stoplist accuracy.** Format terms can also be meaningful subjects. Examples include `maps`, `group portraits`, `aerial views`, `advertisements`, and `correspondence`. Some format descriptions may also be absent from the metadata fields used to generate the stoplist. False positives remove real topics; false negatives allow format descriptions into results.

**Representativeness.** The collection is curated for variety. Associations in the dataset may reflect collection curation rather than the broader distribution of subjects across the Library of Congress.

**Historical terminology.** Catalog descriptions may contain outdated or offensive language. The application works with the supplied metadata and does not claim to modernize or reinterpret historical catalog terminology.

**Freshness.** The system uses a downloaded metadata snapshot. Changes to the live collection are not automatically reflected.

**Kids Mode filtering.** The vocabulary filter is rule-based. It can miss terms that require contextual interpretation and can flag terms that are harmless in a particular record. It should not be treated as a complete content-safety system.

**Image availability.** Representative images depend on preview URLs supplied by the metadata. Not every record necessarily has an available preview image.

---

## 6. Test plan and current test results

The test suite is implemented in `test_pytest.py` and uses pytest.

### 6.1 Current test results

Command:

`python -m pytest -v`

Latest reported result:

| Test | Result |
|---|---|
| `test_canon_normalizes_plural` | Passed |
| `test_segments_splits_subject_heading` | Passed |
| `test_segments_removes_date_segments` | Passed |
| `test_graph_frequency_counts_distinct_items` | Passed |
| `test_graph_cooccurrence_counts_shared_items` | Passed |
| `test_find_topics_returns_matching_nodes` | Passed |
| `test_find_topics_empty_query_returns_empty` | Passed |
| `test_dijkstra_returns_connected_path` | Passed |
| `test_dijkstra_returns_none_when_disconnected` | Passed |
| `test_kid_filter_hides_records_and_adds_context` | Passed |
| `test_representative_record_prefers_preview` | Passed |
| `:test_dijkstra_prefers_lower_cost_path_over_fewer_hops` | PASSED |

**Reported result: 12 passed, 0 failed.**

### 6.2 Further useful checks

The following properties are useful additional validation targets. They should only be marked complete if the corresponding tests or experiments are actually run:

- Edge validity across all graph relationships.
- Dijkstra optimality compared with exhaustive search on small graphs.
- Neighbor ranking against independently calculated Jaccard values.
- Minimum shared-item threshold behavior at boundary values.
- Stoplist exclusion across the entire graph.
- Boolean search behavior for AND, OR, and NOT.
- Minimum and maximum item-count filter behavior.
- Missing or unavailable preview-image handling.

---

## 7. Interface

The project provides a Streamlit interface for exploring the collection.

### 7.1 Adult Mode

Adult Mode provides the full subject-discovery and catalog-exploration experience.

Its functionality includes:

- Searching for subject topics.
- Finding related topics.
- Exploring paths between subjects.
- Searching records using Boolean topic terms.
- Filtering by minimum and maximum item counts.
- Discovering random topics.
- Inspecting catalog record details.
- Viewing representative images when available.

### 7.2 Kids Mode

Kids Mode applies a vocabulary-based filter to collection records.

The vocabulary configuration file, `review/kidfilter_words.txt`, separates terms into categories such as:

- `[HIDE]`: terms that cause a record to be hidden.
- `[CONTEXT]`: terms that trigger a context notice.
- `[IGNORE]`: terms excluded from relevant matching or filtering behavior.
- `[ALLOW]`: terms explicitly allowed despite other matching rules.

Kids Mode uses record text from titles, descriptions, notes, and subject fields to identify vocabulary matches.

This approach is configurable and explainable, but it relies on term matching rather than full contextual understanding.

### 7.3 Record and image display

The interface can show record information and link users back to the Library of Congress catalog.

Representative images are selected from records with preview URLs. The representative-record selection logic considers digitization status, preview availability, title, and description information.

If no suitable preview is available, the interface may display a record without a representative image.

---

## 8. Reproducibility and project files

The project uses Python and Streamlit.

Install dependencies:

`pip install streamlit nltk pytest`

Run the application:

`python -m streamlit run app.py`

Run the tests:

`python -m pytest -v`

Important project files include:

| File | Purpose |
|---|---|
| `app.py` | Streamlit user interface |
| `subject_explorer.py` | Subject normalization, filtering, graph construction, and exploration logic |
| `test_pytest.py` | Automated tests |
| `review/kidfilter_words.txt` | Kids Mode vocabulary configuration |
| `SPEC.md` | System specification and design rationale |
| `AI_LOG.md` | Record of AI assistance and development decisions |
| `data/` | Local dataset files |

The metadata file must be present at the configured data location for the application to load the collection. The easiest way to execute the program is by downloading the v1.3 folder.

---

## 9. Conclusion

The Subject Explorer transforms a collection of Library of Congress metadata into an interactive subject-discovery tool.

Its main technical contribution is the use of a subject co-occurrence graph to support multi-hop exploration. Jaccard similarity and a frequency-based hub penalty provide a way to distinguish more specific subject relationships from generic associations.

The project also includes catalog search, filtering, representative images, and a configurable Kids Mode.

The system does not claim to determine the true semantic meaning of every relationship. Instead, it makes relationships within a defined metadata collection explorable and provides the underlying catalog records as evidence for those relationships.
