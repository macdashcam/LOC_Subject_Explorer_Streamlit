# Library of Congress Subject Explorer

An interactive application for discovering subjects and connections across the Library of Congress (LOC) **Free to Use and Reuse** collection.

**Standalone Application:** (https://locsubjectexplorer.streamlit.app/)

**Created for:** UMSI 507 – Master's Course (AI Log, V3 ReadMe, and Spec placed in top folder to fulfill project requirements. Will be removed after grading.)
**Assignment submission:** `v1.3`  
**Status:** `v1.3` is the current and most complete version of the project.

## Project Overview

The Library of Congress Subject Explorer helps users discover collection materials through subject terms, related topics, and connections between subjects. Rather than requiring users to know the exact catalog terminology, the application provides several ways to explore the collection.

The project includes multiple development versions. The `v1.1` and `v1.2` folders preserve earlier iterations, while **`v1.3` contains the current application and is the version submitted for the class assignment.**

## Current Version: v1.3

The current version is built with Python and Streamlit and includes two experiences:

### Kids Mode
- Curated subject vocabulary for a more approachable browsing experience.
- Visual topic discovery using images from collection records when previews are available.
- Topic pages with representative images and related collection records.
- Vocabulary rules that distinguish terms to hide, terms requiring context, ignored terms, and explicitly allowed terms.

### Adult Mode
- Access to the broader subject vocabulary.
- Subject searching and browsing.
- Boolean topic search using AND, OR, and NOT.
- Filters for the number of collection records associated with a topic.
- Random topic discovery.

### Subject Connections
- A subject network built from co-occurring catalog subjects.
- Related-topic exploration based on shared collection records.
- Shortest-path exploration between two subjects using a weighted graph and Dijkstra's algorithm.
- Links between topics and supporting Library of Congress records.

## Repository Structure

The repository is organized by project version:

```text
LOC_Subject_Explorer_Streamlit/
│
├── v1.1/                  # Earlier development version
│
├── v1.2/                  # Intermediate development version
│
└── v1.3/                  # Current version and assignment submission
    ├── app.py             # Streamlit application
    ├── subject_explorer.py# Data processing and graph functionality
    ├── data/              # Collection metadata
    │   └── metadata.jsonl
    ├── review/            # Kids Mode vocabulary rules
    │   └── kidfilter_words.txt
    ├── test_pytest.py     # Automated tests
    ├── SPEC.md            # Project specification and technical documentation
    └── AI_LOG.md          # Documentation of AI assistance and development decisions
```

The structure above describes the expected organization of the current project; consult the files in `v1.3` for the exact contents.

## Data Source

The application uses metadata from the Library of Congress **Free to Use and Reuse** collection.

- Collection page: https://www.loc.gov/free-to-use/
- Data source: https://data.labs.loc.gov/free-to-use/

The metadata is used to identify subject terms, connect records that share subjects, and display information about individual collection items.

The application expects the metadata file to be named `metadata.jsonl` and located in the `data` directory, unless a different path is supplied in the application sidebar.

## Technical Approach

### Subject Processing

Catalog subject headings are cleaned and normalized before being used in the subject network. Processing includes splitting compound headings, removing date segments and selected catalog noise, and normalizing terms so that equivalent subject phrases can be matched more consistently.

### Subject Network

The application represents subjects as nodes and connects two subjects when they occur together in at least one collection record.

Each subject is associated with the set of records in which it appears. These record sets support topic frequencies, shared-record counts, and related-topic exploration.

### Pathfinding

The application uses Dijkstra's algorithm to find weighted paths between subjects. Edge costs combine subject overlap and a frequency-based penalty:

`cost(a → b) = (1 − Jaccard(a,b)) + λ · ln(freq(b))`

The Jaccard component reflects the overlap between the records associated with two subjects. The frequency penalty discourages paths from relying too heavily on very common subjects. The current implementation uses `λ = 1.0`.

Additional implementation details, design decisions, limitations, and evaluation notes are documented in `v1.3/SPEC.md`.

## Installation and Running the Application

### Requirements

- Python
- Streamlit
- NLTK (used for subject-term normalization and processing)
- Pytest
- The project files and Library of Congress metadata

### Setup

1. Clone or download this repository.
2. Open a terminal and navigate to the current version:

```bash
cd LOC_Subject_Explorer_Streamlit/v1.3
```

3. Install the required packages:

```bash
python -m pip install streamlit nltk pytest
```

4. Confirm that the metadata file is available at:

```text
data/metadata.jsonl
```

5. Start the application:

```bash
python -m streamlit run app.py
```

6. Open the local URL provided by Streamlit in your browser.

If the metadata or Kids Mode vocabulary files are stored elsewhere, update their paths in the application sidebar.


## Running Tests

From the `v1.3` directory, run:

```bash
python -m pytest -v
```

The current documented test suite contains 12 passing tests covering subject normalization, heading segmentation, graph frequency and co-occurrence, topic matching, Dijkstra path behavior, Kids Mode filtering, and representative-record selection.

## Project Documentation

The current version includes additional documentation:

- **`SPEC.md`** – Project goals, data processing, graph construction, algorithm rationale, design decisions, limitations, and testing.
- **`AI_LOG.md`** – Development history documenting project ideation, user-directed decisions, AI assistance, and revisions.
- **`test_pytest.py`** – Automated tests for core application functionality.

## Development History

The repository preserves the project's development across three versions:

- **v1.1:** Earlier project implementation.
- **v1.2:** Intermediate iteration and development.
- **v1.3:** Current implementation, incorporating the latest application functionality, documentation, and tests. This is the version intended for assignment evaluation.

Earlier versions are retained to show the project's progression rather than being presented as the current application.

## Limitations

- Subject relationships are based on shared catalog metadata, not a guarantee of semantic equivalence.
- The quality of topic discovery depends on the original catalog metadata and the subject-cleaning rules.
- Kids Mode uses a curated vocabulary and filtering rules; it is not a guarantee that every displayed record is appropriate for every child.
- Representative images depend on the availability of preview images in the source records.
- A graph path indicates a sequence of shared-subject relationships, not necessarily a direct historical or conceptual relationship.

## Acknowledgments

This project uses metadata and collection materials made available by the Library of Congress through its **Free to Use and Reuse** collection.

Developed as a class project for UMSI 507.
