# Library of Congress Subject Explorer

## Project files
- `app.py`: Streamlit interface with Kids Mode and Adult Mode.
- `subject_explorer.py`: reusable data loading, filtering, graph, and image-selection logic.
- `data/metadata.jsonl`: your Library of Congress metadata file.
- `review/kidfilter_words.txt`: your Kids Mode vocabulary rules.

## Install
```bash
pip install streamlit nltk
```

The first run may download the NLTK WordNet data if it is not already installed.

## Run
From the project folder:
```bash
streamlit run app.py or python -m streamlit run app.py
```

If your metadata or review file is elsewhere, update the paths in the app's sidebar.

## Modes
- Adult Mode uses all input records and the full graph vocabulary. It does not show topic-card photos.
- Kids Mode applies `kidfilter_words.txt`, excludes `[IGNORE]` terms from topic nodes, and shows up to 1000 topics ranked by frequency. It selects a representative image from an associated record's `Preview_url` when one is available.

The current 1000-topic selection is automatic frequency ranking, not yet a manually curated list. Review the generated gallery before treating it as a final child-facing vocabulary.
