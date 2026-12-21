# AI Log Versions 1.1 and 1.2

Platform: Claude AI

2026-11-30 (session 1): first exploration scripts and debugging

Asked: For scripts to measure subject co-occurrence, connectivity, and path quality.

Errors fixed: The first script assumed one JSON object per line and failed on the sample .json file ('list' object has no attribute 'get'). I fixed it after checking the file structure. A later OSError came from running a sys.argv-based script in a Jupyter notebook; I set the path directly.

Kept: Connected-components check, BFS vs. Dijkstra comparison, Jaccard-based edge weights.

2026-11-30 (session 1): evaluating results and rejecting a hypothesis

Claude's claim that the data disproved: Claude guessed the graph was held together by generic hub terms like "united states." I ran a hub-removal experiment. Connectivity barely changed (largest component ~97% even after removing 44 hubs), so the claim was wrong, and I did not use it in SPEC.md.

My own observation: Paths were connecting topics through format and genre terms (color, photographic prints), which are irrelevant to a user. That led to the format stoplist.

Kept from Claude: Building the stoplist from the dataset's own format fields (principled, documentable) instead of a hand-made list; a hub penalty (LAM) in the edge cost.
Rejected: Claude's suggestion to use a narrower stoplist (dropping Genre). Results showed it leaked format terms (lantern slides, chromolithographs, photochrom prints), so I kept the wider one.

Rejected: Claude's suggestion to use a narrower stoplist (dropping Genre). Results showed it leaked format terms (lantern slides, chromolithographs, photochrom prints), so I kept the wider one.

2026-11-30 (session 1): data contract v1 and explore_v2.py

Asked: For a second version of the script with -- splitting of headings, the wide stoplist, topic lookup by word, a hub-pruned BFS baseline, and clearer path examples.

Kept: All of the above, packaged as a SubjectGraph class.
Found by running it and patched: Junk node values (-, n-us) appearing in results, duplicated person names with and without life dates, and lantern slides missing from the stoplist.
Left unfixed (documented as limitations): Near-duplicate topics such as united states / america and new york / new york (state).

2026-11-30 (session 1): SPEC.md draft

Asked: For a draft of the data contract, DS&A decision, falsification line, and limitations using my measured numbers and notes on the project specs.

Kept: The structure and the honest framing that neighbors mode doesn't need a graph while path mode does. Changed / still to verify some ds&a decisions. Numbers marked "v2 run" must be refreshed after rerunning the patched script. The d^L path-count figure is an estimate Claude made from average degree.

Open decision, not yet resolved: Hub-pruned BFS reached 0% hub routing (3.52 hops, 98% reachable) while Dijkstra at LAM=1.0 still routed 37% of paths through hubs (3.21 hops). I will test both on hand-picked related pairs before claiming Dijkstra is better.

2026-12-03 (Session 2):
Platform: Claude AI
Asked: I began working on word filtering primarily for the kid filter. Filtering out unusual words. Requested a script that produces review files (word frequencies, items grouped by set, and an item sheet with an approval column).

review_prep.py
Kept: Added the script as written with path and spec adjustments to a cell in data v2. It contains no term list of its own, and it never overwrites review files that already exist (it writes _new copies). Claude tested it on synthetic data and fixed a tokenizing bug before delivering it.

Did myself: I ran it on a sample of the dataset a few times, then the entire dataset. I reviewed the sets and word list by hand (around the first 1000 terms and scan of the rest), and record what I approved or removed and why. I used ctrl + f to search for terms to potentially flag. Due to time constraints, not everything could be caught manually.

2026-12-11 (Session 3)
Platform: Claude AI

Asked: I wanted a more efficient way to review the subject terms. I also found a lot of clutter (pronouns, acronyms, and overall non-helpful terms still in the list after stoplist filtering).

Decisions: Claude suggested a few different tools for addinitional filtering. I chose nltk because I have used it before and was most familiar with it's style of tokenizing. I kept the updates to the filtering code cells. I then re-ran the filtering script and re-scanned the output manually. The improvements were marginal given the scope of the terminology (addressed around 20% of useless terms). Claude had to be directed and focused for this step, as it's inclination was to spend too much time on the filtering step. It was unable to develop an efficient solution and needed heavy guidance. Displayed conceptual thinking weaknesses.

 
# AI Log Versions 1.3 (Current)

**Date:** December 16 through 20, 2026  
**AI tools:** ChatGPT (GPT-6), Microsoft Copilot

---

## Session 1 — Confirming the subject graph and search methods - Dec 16
Platform: Microsoft Copilot

### My contributions and instructions

- Reevaluated weighted graph and algorithmic decisions made in version 1 and 2 before planning for additional features.

### AI assistance

- Helped explain algorithmic trade-offs and document complexity and limitations.

### My evaluation and decisions

- Retained Dijkstra as the weighted path-finding approach.
- Used a configurable hub penalty.
- Chose the current `LAM = 1.0` setting as a practical design choice.
- Had already conducted a BFS-versus-Dijkstra comparison during earlier development. This was part of the project's evaluation, not a new test introduced by AI in the final session.
- Recognized that a mathematically lower-cost path does not automatically mean a semantically better explanation of a relationship.

---

## Session 2 — Designing the Kids Mode vocabulary filter - Dec 18
Platform: ChatGPT

### My contributions and instructions

- Identified the need for a more accessible version of the explorer for younger users.
- Directed the development of a Kids Mode rather than simply removing all potentially difficult historical subjects.
- Wanted the filter to distinguish between subjects that should be hidden, subjects that need context, and terms that should remain available.
- Developed and refined the vocabulary review approach using separate categories:
  - `[CONTEXT]`
  - `[HIDE]`
  - `[IGNORE]`
  - `[ALLOW]`
- Evaluated the filter's results and questioned whether its behavior was appropriate.
- Asked for help interpreting the filter's output rather than automatically accepting every classification.

### AI assistance

- Helped develop and review the codebase for filtering logic.
- Assisted with matching vocabulary terms against record metadata.
- Helped troubleshoot vocabulary classification and matching behavior.

### My evaluation and decisions

A reported filter run produced:

| Result | Records |
|---|---:|
| Total records | 2,610 |
| Visible | 2,581 |
| Hidden | 29 |
| Context notices | 45 |

I evaluated the results and continued refining the vocabulary rather than treating the filter as an authoritative content-moderation system.

The filter is intended as a practical accessibility layer, not a guarantee that every difficult or sensitive subject will be classified perfectly. This is a test tool.

---
## 2026-12-18 (Session 3):
Platform: ChatGPT

### Code and application structure
Asked: Wanted reccomended tools for converting the existing notebook and command line tool to a graphical user interface.
- Reviewed the existing Python project, including subject_explorer.py, the terminal-based explorer, SubjectGraph, and KidFilter.
- Helped plan a reusable engine and a Streamlit interface rather than replacing the existing project.
- Assisted with creating a starter application structure, including app.py, supporting files, and documentation.
- Preserved the existing notebook and underlying project code.
Kept: Maintained the code base for app.py with slight edits to graphical interafce/structure and item count of outputs. Experimented with different item count outputs manually and tested for visual quality consistency.

## Session 4 — Expanding the explorer's functionality - Dec 19
Platform: ChatGPT

### My contributions and instructions

- Directed the addition of Boolean search functionality so users could combine, broaden, or exclude search terms.
- Wanted minimum and maximum item-count filters to help users narrow the results by collection size.
- Asked for a random-topic feature to make exploration possible without requiring users to know what to search for.
- Continued developing the distinction between subject exploration and catalog searching.
- Wanted the application to support multiple ways of discovering records rather than functioning as only a graph visualization.

### AI assistance

- Helped with implementation and debugging of search and filtering functionality.
- Helped distinguish topic matching from record-level filtering.

### Result

The application developed three complementary forms of exploration:

1. **Topic exploration:** find and explore subject terms.
2. **Path exploration:** investigate connections between two subjects.
3. **Catalog exploration:** search records using Boolean terms and item-count constraints.

### Additional Decisions
- I edited code and moved the topic selection above the gallery in Kid Mode and linked records to topics for path exploration module. 
---

## Session 5 — Requesting collection images for Kids Mode - Dec 19
Platform: ChatGPT

### My contributions and instructions

I identified a weakness in the Kids Mode presentation: generated topic terms could be difficult to understand without a visual example.

I specifically requested that:

- Each generated term or category should ideally display an image.
- The image should come from the Library of Congress collection whenever possible.
- The image should represent the topic rather than being an unrelated decorative image.
- The system should use the existing metadata to identify an appropriate collection item.

This was a user-experience requirement I introduced after evaluating the existing Kids Mode functionality.

### AI assistance
- Added code for task

### Result

The project includes:

- `representative_record(graph, node)`
- `preview_url(record)`

The representative-record logic considers preview availability and other record information when selecting an item to represent a subject.

---


## Session 6 — Testing and debugging 2026-12-19
Platform: VS-Code Microsoft Copilot

### My contributions and instructions

- Shared a draft copy of my pytest for review
- Ran the project tests and reported the actual terminal output.
- Identified that my pytest initially collected zero tests.
- Followed up with the test-file naming issue and renamed the file to `test_pytest.py` and changed file location path.
- Clarified that the BFS-versus-Dijkstra comparison had already been performed during earlier development (version 1), avoiding unnecessary repetition.

### AI assistance

- Explained pytest test discovery conventions.
- Helped diagnose the zero-test collection problem.
- Reviewed which behaviors were covered and which remained untested in draft and made suggestions.

### Verified test result

Command:

`python -m pytest -v`

Reported result:

**12 passed in 2.81 seconds**

The tests cover:
- Plural normalization.
- Subject-heading segmentation.
- Date-segment removal.
- Graph frequency counts.
- Graph co-occurrence counts.
- Topic matching.
- Empty topic queries.
- Connected and disconnected Dijkstra paths.
- Kids Mode filtering and contextual notices.
- Representative-record selection.

The passing tests demonstrate that these particular test cases work. They do not establish that every application feature or graph invariant has been tested.

---

## Session 7 — Updating project documentation - 2026-12-20
Platform: ChatGPT

### My contributions and instructions

- I wanted the documentation to distinguish implemented functionality from earlier plans and unfinished ideas. Folders v1.1 and v1.2 specs were included to show project direction and development overtime, as well as contextual notes.
- Asked for an AI log documenting the assistance provided during development.
- Added instances of my own ideation and instructions, not just list the work AI performed.

### AI assistance

- Reviewed the previously supplied specification.
- Helped consolidate technical descriptions of the dataset, subject cleaning, graph construction, path algorithm, and interface.
- Helped distinguish historical experimental measurements from current implementation details.
- Helped document test coverage and limitations.
- Drafted and revised this AI log.

### Result

The documentation was organized into:
- `SPEC.md` — technical specification and design rationale.
- `AI_LOG.md` — record of AI assistance and my development process.

---

## Summary of Human-Led Ideation and Decisions

The following project directions originated from my goals, questions, evaluations, and instructions throughout development:

1. **Discovery over conventional search:** I wanted users to discover subjects and relationships even when they did not know the exact catalog terminology.
2. **Graph-based relationships:** I pursued subject co-occurrence as a way of connecting topics through actual collection records.
3. **Managing graph hubs:** I investigated the problem of common subjects dominating paths and evaluated a weighted penalty approach.
4. **A separate Kids Mode:** I wanted a more accessible experience with a vocabulary filter that could distinguish hidden subjects from subjects requiring context.
5. **Visual topic discovery:** I requested representative images from the actual Library of Congress collection for generated topics using LOC metadata fields I was familiar with.
6. **Multiple exploration methods:** I directed the addition of Boolean search, item-count filtering, random-topic selection, and path exploration.
7. **Practical vocabulary review:** I questioned and edited overly broad automated flags when they produced too many false positives for manual review.
8. **Testing and verification:** I ran tests, reported errors, corrected test discovery, and asked what remained to be verified.
9. **Documentation accuracy:** I requested that my notes be formatted for the specification documentation and AI logs.

## Overall Role of AI

AI served as a technical collaborator and development aid. It helped explain concepts, troubleshoot errors, review code and tests, and prepare documentation.

It did not independently establish the project's goals or determine which features were desirable. I supplied the project direction, identified usability problems, requested specific functionality, evaluated outputs, made design decisions, and determined which suggestions to retain.

## Final Project Status

The project currently includes:

- A Streamlit interface.
- Adult Mode and Kids Mode.
- A subject graph built from Library of Congress metadata.
- Topic search and related-topic exploration.
- Weighted shortest-path exploration.
- Boolean catalog search.
- Minimum and maximum item-count filters.
- Random-topic selection.
- Kids Mode vocabulary filtering and context notices.
- Representative collection-image selection.
- A pytest suite with 12 reported passing tests.


