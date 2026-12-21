"""Streamlit interface for the Library of Congress Subject Explorer.

Provides Kids and Adult modes for exploring Library of Congress records
through subject search, topic discovery, related subjects, and graph paths.
"""

from pathlib import Path
import random
import re
import streamlit as st

from subject_explorer import (
    build_graph,
    kid_topic_nodes,
    load_records,
    preview_url,
    record_context_notices,
    representative_record,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "metadata.jsonl"
KID_WORDS_PATH = BASE_DIR / "review" / "kidfilter_words.txt"

st.set_page_config(
    page_title="Library of Congress Subject Explorer",
    page_icon="📚",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main-title {font-size: 2.25rem; font-weight: 750; margin-bottom: 0;}
    .subtitle {color: #687386; margin-top: .25rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

@st.cache_data(show_spinner="Loading Library of Congress records...")
def get_records(path_string):
    return load_records(path_string)

@st.cache_resource(show_spinner="Building subject network...")
def get_graphs(path_string, kid_words_string):
    records = get_records(path_string)
    adult_graph, _ = build_graph(records, kid_mode=False)
    if Path(kid_words_string).exists():
        kids_graph, kids_notices = build_graph(
            records, kid_words_path=kid_words_string, kid_mode=True
        )
    else:
        kids_graph, kids_notices = None, {}
    return adult_graph, kids_graph, kids_notices, len(records)

st.markdown('<div class="main-title">📚 Library of Congress Subject Explorer</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Explore connections across photographs, people, places, and history.</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Explore")
    mode = st.radio("Choose an experience", ["Kids Mode", "Adult Mode"], index=0)
    st.caption(
        "Kids Mode offers a curated visual experience. Adult Mode searches "
        "the full subject vocabulary."
    )
    data_path = st.text_input("Metadata JSONL path", str(DATA_PATH))
    words_path = st.text_input("Kids vocabulary file", str(KID_WORDS_PATH), disabled=(mode == "Adult Mode"))

if not Path(data_path).exists():
    st.error(f"Metadata file not found: {data_path}")
    st.info("Place metadata.jsonl in the project's data folder, or update the path in the sidebar.")
    st.stop()

if mode == "Kids Mode" and not Path(words_path).exists():
    st.error(f"Kids vocabulary file not found: {words_path}")
    st.info("Place kidfilter_words.txt in the project's review folder, or update the path in the sidebar.")
    st.stop()

try:
    adult_graph, kids_graph, kids_notices, total_records = get_graphs(
        str(Path(data_path).resolve()),
        str(Path(words_path).resolve()) if mode == "Kids Mode" else str(Path(words_path)),
    )
except Exception as exc:
    st.exception(exc)
    st.stop()

is_kids = mode == "Kids Mode"
graph = kids_graph if is_kids else adult_graph
context_notices = kids_notices if is_kids else {}
if is_kids:
    topic_nodes = kid_topic_nodes(graph, 1000)
    st.caption(f"Kids Mode · {len(topic_nodes)} curated topics · {len(graph.records):,} visible records from {total_records:,}")
else:
    topic_nodes = sorted(graph.freq, key=lambda n: graph.display[n].casefold())
    st.caption(f"Adult Mode · {len(topic_nodes):,} searchable subject terms · {total_records:,} original records")

st.divider()

# Topic tools: boolean matching, item-count filtering, and random discovery.
st.subheader("Explore topics")

def topic_contains(node, term):
    """Whole-word, case-insensitive match against a displayed topic name."""
    term = term.strip()
    if not term:
        return False
    return re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", graph.display[node], re.IGNORECASE) is not None

boolean_results_key = f"boolean_topic_results_{mode}"

with st.expander("Boolean topic search", expanded=False):
    bool_col1, bool_col2, bool_col3 = st.columns([2, 1, 2])
    with bool_col1:
        term_one = st.text_input("First topic term", placeholder="e.g. nurses", key="bool_term_one")
    with bool_col2:
        boolean_operator = st.selectbox("Operator", ["AND", "OR", "NOT"], key="bool_operator")
    with bool_col3:
        term_two = st.text_input("Second topic term", placeholder="e.g. hospitals", key="bool_term_two")

    if st.button("Find topics", key="run_boolean_search"):
        if not term_one.strip() or not term_two.strip():
            st.warning("Enter both terms to run a Boolean search.")
        else:
            eligible = set(topic_nodes)
            left_hits = {n for n in eligible if topic_contains(n, term_one)}
            right_hits = {n for n in eligible if topic_contains(n, term_two)}
            if boolean_operator == "AND":
                boolean_hits = left_hits & right_hits
            elif boolean_operator == "OR":
                boolean_hits = left_hits | right_hits
            else:
                boolean_hits = left_hits - right_hits
            boolean_hits = sorted(boolean_hits, key=lambda n: (-graph.freq[n], graph.display[n].casefold()))
            st.session_state[boolean_results_key] = boolean_hits

    boolean_hits = st.session_state.get(boolean_results_key, [])
    if boolean_hits:
        st.caption(f"{len(boolean_hits):,} matching topics · counts are collection records per topic")
        labels = {f"{graph.display[n]} · {graph.freq[n]:,} items": n for n in boolean_hits[:200]}
        chosen_label = st.selectbox("Matching Boolean topics", list(labels), key="boolean_topic_choice")
        if st.button("Open selected Boolean topic", key="open_boolean_topic"):
            st.session_state["selected_topic"] = labels[chosen_label]
            st.rerun()
    elif boolean_results_key in st.session_state:
        st.info("No topics matched that Boolean search in this mode.")

with st.expander("Find topics by number of collection items", expanded=False):
    max_count = max(graph.freq.values(), default=1)
    count_col1, count_col2 = st.columns(2)
    with count_col1:
        min_items = st.number_input("Minimum items", min_value=1, max_value=max_count, value=1, step=1, key=f"min_items_{mode}")
    with count_col2:
        max_items = st.number_input("Maximum items", min_value=1, max_value=max_count, value=max_count, step=1, key=f"max_items_{mode}")
    count_sort = st.selectbox("Order", ["Most items first", "Fewest items first"], key=f"count_sort_{mode}")
    if min_items > max_items:
        st.warning("Minimum items must be less than or equal to maximum items.")
    else:
        count_matches = [n for n in topic_nodes if min_items <= graph.freq[n] <= max_items]
        count_matches.sort(key=lambda n: (graph.freq[n], graph.display[n].casefold()), reverse=(count_sort == "Most items first"))
        st.caption(f"{len(count_matches):,} topics in this range")
        if count_matches:
            count_labels = {f"{graph.display[n]} · {graph.freq[n]:,} items": n for n in count_matches[:300]}
            count_choice = st.selectbox("Topics in this item-count range", list(count_labels), key=f"count_choice_{mode}")
            if st.button("Open selected topic", key=f"open_count_topic_{mode}"):
                st.session_state["selected_topic"] = count_labels[count_choice]
                st.rerun()

random_col1, random_col2 = st.columns([1, 4])
with random_col1:
    if st.button("🎲 Random topic", use_container_width=True):
        if topic_nodes:
            st.session_state["selected_topic"] = random.choice(topic_nodes)
            st.rerun()
with random_col2:
    st.caption("Pick a random eligible topic from the current mode.")

# Search and select a subject.
st.subheader("Find a topic")
query = st.text_input(
    "Search subjects",
    placeholder="Try nurses, lighthouses, families, or horse racing",
    label_visibility="collapsed",
)
if query.strip():
    matches = graph.find_topics(query, limit=30)
    if is_kids:
        allowed = set(topic_nodes)
        matches = [node for node in matches if node in allowed]
    if matches:
        options = {f"{graph.display[n]}  ·  {graph.freq[n]:,} records": n for n in matches}
        selected_label = st.selectbox("Matching topics", list(options.keys()))
        selected_node = options[selected_label]
    else:
        selected_node = None
        st.warning("No matching topic found. Try another word or a shorter phrase.")
else:
    selected_node = None

if not is_kids:
    with st.expander("Browse the full subject vocabulary"):
        browse_query = st.text_input("Filter vocabulary", key="adult_browse")
        browse_nodes = [
            n for n in topic_nodes
            if not browse_query or browse_query.casefold() in graph.display[n].casefold()
        ][:100]
        st.write(" · ".join(graph.display[n] for n in browse_nodes) if browse_nodes else "No terms match.")



if selected_node is None and st.session_state.get("selected_topic") in graph.freq:
    selected_node = st.session_state["selected_topic"]

if selected_node is not None:
    st.session_state["selected_topic"] = selected_node
    st.divider()
    st.header(graph.display[selected_node].title())
    item_ids = sorted(graph.items_by_node[selected_node])
    related_items, related_topics = graph.neighbors([selected_node], k=10)

    if is_kids:
        featured = representative_record(graph, selected_node)
        featured_image = preview_url(featured)
        if featured_image:
            st.image(featured_image, width=520)
        if featured:
            st.caption(
                f"{featured.get('Title') or 'Untitled'}"
                + (f" · {', '.join(featured.get('Source_collection', []))}" if isinstance(featured.get('Source_collection'), list) else "")
            )
            if featured.get("Url"):
                st.link_button("View original Library of Congress record", featured["Url"])
            notices = record_context_notices(featured, context_notices)
            for notice in notices:
                st.warning(notice)
    else:
        st.caption("Adult Mode displays catalog records and subject relationships without topic-card images.")

    st.markdown(f"**{len(item_ids):,} records** connected to this topic")
    with st.expander("Related topics", expanded=True):
        if related_topics:
            for node, shared, jaccard in related_topics:
                st.write(f"**{graph.display[node].title()}** — {shared} shared records · overlap {jaccard:.2f}")
        else:
            st.write("No related topics meet the shared-record threshold.")

    st.subheader("Collection records")
    page_size = 8
    page_count = max(1, (len(item_ids) + page_size - 1) // page_size)
    page = st.number_input("Page", min_value=1, max_value=page_count, value=1, step=1)
    start = (page - 1) * page_size
    for record_index in item_ids[start:start + page_size]:
        record = graph.records[record_index]
        title = record.get("Title") or "Untitled record"
        with st.expander(title):
            description = record.get("Description", [])
            if isinstance(description, list):
                description = " ".join(str(x) for x in description)
            if description:
                st.write(description)
            if is_kids:
                for notice in record_context_notices(record, context_notices):
                    st.warning(notice)
            collections = record.get("Source_collection", [])
            if isinstance(collections, list) and collections:
                st.caption("Collection: " + ", ".join(map(str, collections)))
            if record.get("Url"):
                st.link_button("Open Library of Congress record", record["Url"])

# Internal collection record viewer
selected_record_index = st.session_state.get("selected_record_index")

if selected_record_index is not None:
    if 0 <= selected_record_index < len(graph.records):
        record = graph.records[selected_record_index]

        st.divider()
        st.header("Collection record")

        if st.button("Close record details", key="close_record_details"):
            st.session_state["selected_record_index"] = None
            st.rerun()

        image_url = preview_url(record)
        if image_url:
            st.image(image_url, width=520)

        st.subheader(record.get("Title") or "Untitled record")

        description = record.get("Description", [])
        if isinstance(description, list):
            description = " ".join(str(x) for x in description)
        if description:
            st.write(description)

        notes = record.get("Notes", [])
        if isinstance(notes, list):
            notes = " ".join(str(x) for x in notes)
        if notes:
            st.caption("Notes: " + str(notes))

        for field in ["Subject_headings", "Subjects"]:
            values = record.get(field, [])
            if isinstance(values, list) and values:
                st.write(f"**{field.replace('_', ' ')}:**")
                st.write(", ".join(str(x) for x in values))

        if record.get("Url"):
            st.link_button(
                "View original Library of Congress record",
                record["Url"]
            )

# Kids topic gallery. Cards are built from real records and their Preview_url.
if is_kids and not query.strip():
    st.subheader("Discover a topic")
    st.caption("Showing a selection of frequently occurring topics. Search above to find a particular subject.")
    gallery_nodes = topic_nodes[:24]
    cols = st.columns(3)
    for index, node in enumerate(gallery_nodes):
        record = representative_record(graph, node)
        with cols[index % 3]:
            with st.container(border=True):
                image_url = preview_url(record)
                if image_url:
                    st.image(image_url, use_container_width=True)
                else:
                    st.markdown("🖼️")
                    st.caption("No preview image available")
                st.markdown(f"**{graph.display[node].title()}**")
                st.caption(f"{graph.freq[node]:,} connected records")
                if st.button("Explore topic", key=f"topic_{index}_{node}", use_container_width=True):
                    st.session_state["selected_topic"] = node
                    st.rerun()

# Graph path exploration: a second way to use the graph.

st.divider()
st.subheader("How are two topics connected?")

col_a, col_b = st.columns(2)

with col_a:
    start_query = st.text_input(
        "Starting topic",
        placeholder="e.g. food supply",
        key="path_start"
    )

with col_b:
    end_query = st.text_input(
        "Destination topic",
        placeholder="e.g. nurses",
        key="path_end"
    )

path_key = f"connection_path_{mode}"

if st.button("Find connection", type="primary"):
    starts = graph.find_topics(start_query, limit=1) if start_query else []
    ends = graph.find_topics(end_query, limit=1) if end_query else []

    if not starts or not ends:
        st.warning("Please enter two topics that exist in this mode's vocabulary.")
        st.session_state[path_key] = None
    else:
        st.session_state[path_key] = graph.dijkstra(starts[0], ends[0])

path = st.session_state.get(path_key)

if path:
    st.success(
        " → ".join(graph.display[node].title() for node in path)
    )

    for left, right in zip(path, path[1:]):
        st.markdown(
            f"### {graph.display[left].title()} + "
            f"{graph.display[right].title()}"
        )

        shared_ids = sorted(
            graph.items_by_node[left] & graph.items_by_node[right]
        )

        if not shared_ids:
            st.caption("No shared collection records found.")
            continue

        for record_index in shared_ids[:8]:
            record = graph.records[record_index]
            title = record.get("Title") or "Untitled record"

            if st.button(
                f"📄 {title}",
                key=f"path_record_{mode}_{left}_{right}_{record_index}",
                use_container_width=True
            ):
                st.session_state["selected_record_index"] = record_index
                st.rerun()

        if len(shared_ids) > 8:
            st.caption(
                f"Showing 8 of {len(shared_ids)} shared records."
            )

elif path is not None:
    st.info("No connection was found between those topics.")
