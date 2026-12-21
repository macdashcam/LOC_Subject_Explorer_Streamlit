"""Pytest tests for the Subject Explorer's data processing and graph features.

Tests subject normalization, graph construction, topic search, Dijkstra
pathfinding, Kids Mode filtering, and representative record selection.
"""

import json
import pytest

from subject_explorer import (
    SubjectGraph,
    canon,
    segments,
    build_stoplist,
    KidFilter,
    build_graph,
    representative_record,
    preview_url,
)


def rec(i, subjects=(), headings=(), **extra):
    r = {
        "Id": str(i),
        "Title": f"Item {i}",
        "Subjects": list(subjects),
        "Subject_headings": list(headings),
    }
    r.update(extra)
    return r


def test_canon_normalizes_plural():
    assert canon("lighthouses") == canon("lighthouse")


def test_segments_splits_subject_heading():
    result = segments("Animals -- Horses -- History")
    assert result == ["animals", "horses", "history"]


def test_segments_removes_date_segments():
    result = segments("Photography -- 1900-1920")
    assert result == ["photography"]


def test_graph_frequency_counts_distinct_items():
    records = [
        rec(1, subjects=["Horses", "Horses"]),
        rec(2, subjects=["Horses"]),
        rec(3, subjects=["Dogs"]),
    ]

    g = SubjectGraph(records, set())

    assert g.freq["horse"] == 2


def test_graph_cooccurrence_counts_shared_items():
    records = [
        rec(1, subjects=["Horses", "Dogs"]),
        rec(2, subjects=["Horses", "Dogs"]),
        rec(3, subjects=["Horses"]),
    ]

    g = SubjectGraph(records, set())

    assert g.co[("dog", "horse")] == 2


def test_find_topics_returns_matching_nodes():
    records = [
        rec(1, subjects=["Horse racing"]),
        rec(2, subjects=["Horse breeding"]),
        rec(3, subjects=["Dogs"]),
    ]

    g = SubjectGraph(records, set())

    results = g.find_topics("horse")

    assert set(results) == {"horse racing", "horse breeding"}


def test_find_topics_empty_query_returns_empty():
    g = SubjectGraph([rec(1, subjects=["Horses"])], set())

    assert g.find_topics("") == []


def test_dijkstra_returns_connected_path():
    records = [
        rec(1, subjects=["Horses", "Racing"]),
        rec(2, subjects=["Racing", "History"]),
    ]

    g = SubjectGraph(records, set())

    path = g.dijkstra("horse", "history")

    assert path == ["horse", "racing", "history"]


def test_dijkstra_returns_none_when_disconnected():
    records = [
        rec(1, subjects=["Horses"]),
        rec(2, subjects=["Dogs"]),
    ]

    g = SubjectGraph(records, set())

    assert g.dijkstra("horse", "dog") is None


def test_kid_filter_hides_records_and_adds_context(tmp_path):
    vocab = tmp_path / "kidfilter_words.txt"
    vocab.write_text(
        "[HIDE]\n"
        "violence\n"
        "[CONTEXT]\n"
        "slavery|This topic needs historical context.\n",
        encoding="utf-8",
    )

    records = [
        rec(1, subjects=["Horses"]),
        rec(2, subjects=["Violence"]),
        rec(3, subjects=["Slavery"]),
    ]

    kid_filter = KidFilter(vocab)
    visible, notices = kid_filter.filter_records(records)

    assert [r["Id"] for r in visible] == ["1", "3"]
    assert kid_filter.get_context(records[2]) == [
        "This topic needs historical context."
    ]


def test_representative_record_prefers_preview():
    records = [
        rec(1, subjects=["Horses"], Preview_url=[]),
        rec(2, subjects=["Horses"], Preview_url=["https://example.org/image.jpg"]),
    ]

    g = SubjectGraph(records, set())

    result = representative_record(g, "horse")

    assert result["Id"] == "2"
    assert preview_url(result) == "https://example.org/image.jpg"

def test_dijkstra_prefers_lower_cost_path_over_fewer_hops(monkeypatch):
    """Dijkstra should minimize total edge cost, not simply the number of hops."""
    g = SubjectGraph([], set())

    # The direct route costs 5. The two-edge route costs only 2.
    # A hop-based search could incorrectly choose the direct route.
    adjacency = {
        "start": [("end", 5.0), ("via", 1.0)],
        "end": [("start", 5.0), ("via", 1.0)],
        "via": [("start", 1.0), ("end", 1.0)],
    }

    monkeypatch.setattr(g, "adjacency", lambda lam: adjacency)

    path = g.dijkstra("start", "end", lam=0)

    assert path == ["start", "via", "end"]
