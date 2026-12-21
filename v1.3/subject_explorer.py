import collections
import heapq
import itertools
import json
import math
import re
from pathlib import Path

HUB = 100            # nodes on more than this many items are hubs
LAM = 1.0            # hub-penalty strength used for path queries
MIN_SHARED = 2       # neighbor must share at least this many items
MAX_MATCHED = 8      # find_topics keeps the 8 most frequent matching headings (SPEC limitation)
PAGE = 8             # items shown per page

HAND_STOP = {"color", "hand-colored", "lantern slides"}
ALLOW = {"ethnography"}


# ------------------------------------------------------------- lemmatizing
def _make_lemmatizer():
    """WordNet noun lemmatizer; falls back to a crude plural stripper if NLTK/WordNet is missing."""
    try:
        from nltk.stem import WordNetLemmatizer
        lem = WordNetLemmatizer()
        try:
            lem.lemmatize("tests")
        except LookupError:
            import nltk
            nltk.download("wordnet", quiet=True)
            lem.lemmatize("tests")
        return lambda w: lem.lemmatize(w, pos="n")
    except Exception:
        print("(NLTK/WordNet unavailable: using simple plural stripping. "
              "pip install nltk to improve matching.)")

        def crude(w):
            if len(w) > 4 and w.endswith("ies"):
                return w[:-3] + "y"
            if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
                return w[:-1]
            return w
        return crude


_lemma = _make_lemmatizer()
_ALPHA = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*")


def canon(text):
    """Lemmatized form of a phrase, used only as an internal key.
    'lighthouses' -> 'lighthouse'; 'united states' -> 'united state' (display name stays 'united states')."""
    return _ALPHA.sub(lambda m: _lemma(m.group(0)), text.lower())


# ------------------------------------------------------------------ parsing
def as_list(v):
    if not v:
        return []
    return [v] if isinstance(v, str) else list(v)


DATE_SEG = re.compile(r"^\d{4}(?:-\d{4})?$")
LIFE_DATES = re.compile(r",\s*[\d\-?c.\s]+$")
AREA_CODE = re.compile(r"[a-z]{1,2}-[a-z]{2}")


def segments(raw):
    """Split one heading into normalized segments (SPEC section 2.3 rules 1-5)."""
    parts = re.split(r"\s*--\s*", raw.strip().lower())
    segs = []
    for p in parts:
        p = p.strip(" ,")
        if p.count(",") >= 2 and LIFE_DATES.search(p):      # 'holiday, billie, 1915-1959'
            p = LIFE_DATES.sub("", p).strip(" ,")
        if not p or DATE_SEG.match(p):
            continue
        if not re.search(r"[^\W\d_]", p) or AREA_CODE.fullmatch(p):   # '-', 'n-us'
            continue
        segs.append(p)
    if len(segs) > 1 and segs[0] == "united states":
        segs = segs[1:]
    return segs

def build_stoplist(records):
    stop = set()
    for r in records:
        for fld in ("Medium", "Original_format", "Type_of_resource", "Genre"):
            for v in as_list(r.get(fld)):
                segs = segments(v)
                if segs:
                    stop.add(canon(segs[0]))
    return (stop | {canon(t) for t in HAND_STOP}) - {canon(t) for t in ALLOW}

# --------------------------------------------------------------------
# KID-FRIENDLY MODE


def load_kids_words(path):
    """Load context, hide, ignore, and allow terms from one file."""
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Kids vocabulary file not found: {path}")

    sections = {
        "CONTEXT": {},
        "HIDE": set(),
        "IGNORE": set(),
        "ALLOW": set(),
    }

    current_section = None

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1].upper()
            if current_section not in sections:
                raise ValueError(f"Unknown section: {current_section}")
            continue

        if current_section is None:
            continue

        if current_section == "CONTEXT":
            term, separator, message = line.partition("|")
            term = canon(term.strip())

            if term:
                sections["CONTEXT"][term] = (
                    message.strip() if separator else
                    "This topic may need historical or grown-up context."
                )
        else:
            sections[current_section].add(canon(line))

    allowed = sections["ALLOW"]

    sections["CONTEXT"] = {
        term: message
        for term, message in sections["CONTEXT"].items()
        if term not in allowed
    }

    sections["HIDE"] -= allowed
    sections["IGNORE"] -= allowed

    return sections





class KidFilter:
    """Filter records and attach historical context notices."""

    def __init__(self, words_path):
        words = load_kids_words(words_path)

        self.context_terms = words["CONTEXT"]
        self.hide_terms = words["HIDE"]
        self.ignore_terms = words["IGNORE"]

    def item_text(self, record):
        fields = (
            "Title", "Description", "Notes",
            "Subject_headings", "Subjects"
        )

        values = []
        for field in fields:
            values.extend(as_list(record.get(field)))

        return canon(" ".join(str(v) for v in values if v))

    def matching_terms(self, record, terms):
        text = self.item_text(record)

        return {
            term for term in terms
            if re.search(
                r"(?<![\w])" + re.escape(term) + r"(?![\w])",
                text
            )
        }

    def is_hidden(self, record):
        return bool(self.matching_terms(record, self.hide_terms))

    def get_context(self, record):
        matches = self.matching_terms(record, self.context_terms)
        return [self.context_terms[term] for term in sorted(matches)]

    def filter_records(self, records):
        visible = []
        context_notices = {}

        for record in records:
            if self.is_hidden(record):
                continue

            visible.append(record)
            notices = self.get_context(record)

            if notices:
                context_notices[id(record)] = notices

        return visible, context_notices

# NLTK Noun Lemmatizer Stoplist

NOUN_NOISE = {
    # Catalog and metadata terminology
    "title", "information", "collection", "library",
    "congress", "print", "prints", "photograph",
    "photographs", "photo", "image", "item",
    "caption", "credit", "copyright", "keywords",
    "archive", "purchase", "gift", "copy",
    "number", "date", "dates", "note", "notes",
    "description", "data", "forms", "form",
    "division", "office", "staff", "series",
    "batch", "transfer", "temp", "verso",
    "roll", "frame", "line", "part", "states",
    "state", "site", "service", "work",
    "shows", "view", "views",

    # Technical metadata
    "http", "url", "lac", "aacr", "fqc",
    "fpg", "lc",

    # Common collection and catalog terms
    "negative", "negatives", "card", "film",
    "photographer", "project",

    # Known non-subject terms
    "color", "colors",
}

NOUN_NOISE = {canon(word) for word in NOUN_NOISE}
#---------------------------------------------------------

# SUBJECT GRAPH CONSTRUCTION
# -------------------------------------------------------------------- graph
class SubjectGraph:
    """Co-occurrence graph of lemmatized subject nodes.

    Invariants:
      - every node key is canon(segment) and is not in the stoplist
      - freq[n] == len(items_by_node[n])
      - (a, b) in co implies a < b; co[(a, b)] = number of items carrying both
      - all edge costs >= 0 (required by Dijkstra)
      - display[n] is the most common original spelling of node n
    """

    def __init__(self, records, stop):
        self.records = records
        surface = collections.defaultdict(collections.Counter)
        self.item_nodes = []
        for r in records:
            ns = set()
            for fld in ("Subject_headings", "Subjects"):
                for raw in as_list(r.get(fld)):
                    for seg in segments(raw):
                        key = canon(seg)
                        if key in stop:
                            continue
                        ns.add(key)
                        surface[key][seg] += 1
            self.item_nodes.append(sorted(ns))
        self.display = {k: c.most_common(1)[0][0] for k, c in surface.items()}
        self.items_by_node = collections.defaultdict(set)
        for i, ns in enumerate(self.item_nodes):
            for n in ns:
                self.items_by_node[n].add(i)
        self.freq = {n: len(s) for n, s in self.items_by_node.items()}
        self.co = collections.Counter()
        for ns in self.item_nodes:
            for a, b in itertools.combinations(ns, 2):
                self.co[(a, b)] += 1
        self._adj = {}

    def adjacency(self, lam):
        """node -> [(neighbor, cost)], cost = (1 - Jaccard) + lam * ln(freq of node entered)."""
        if lam not in self._adj:
            adj = collections.defaultdict(list)
            f = self.freq
            for (a, b), c in self.co.items():
                w = 1 - c / (f[a] + f[b] - c)
                adj[a].append((b, w + lam * math.log(f[b])))
                adj[b].append((a, w + lam * math.log(f[a])))
            self._adj[lam] = adj
        return self._adj[lam]

    def dijkstra(self, s, t, lam=LAM):
        adj = self.adjacency(lam)
        dist, prev, done, pq = {s: 0.0}, {s: None}, set(), [(0.0, s)]
        while pq:
            d, u = heapq.heappop(pq)
            if u in done:
                continue
            done.add(u)
            if u == t:
                break
            for v, w in adj[u]:
                if d + w < dist.get(v, float("inf")):
                    dist[v] = d + w
                    prev[v] = u
                    heapq.heappush(pq, (d + w, v))
        if t not in prev:
            return None
        path = []
        while t is not None:
            path.append(t)
            t = prev[t]
        return path[::-1]

    def find_topics(self, phrase, limit=MAX_MATCHED):
        """Nodes containing the lemmatized phrase as whole words, most frequent first."""
        q = canon(phrase).strip()
        if not q:
            return []
        pat = re.compile(r"(?<![\w])" + re.escape(q) + r"(?![\w])")
        hits = [n for n in self.freq if pat.search(n)]
        if not hits and len(q) >= 6 and " " not in q:
            # Fallback for derived forms WordNet can't merge (slavery ~ slave):
            # match any node containing a word that starts with the first 5 letters.
            pre = re.compile(r"(?<![\w])" + re.escape(q[:5]))
            hits = [n for n in self.freq if pre.search(n)]
        return sorted(hits, key=lambda n: -self.freq[n])[:limit]

    def neighbors(self, matched, k=8, min_shared=MIN_SHARED):
        """(items, rows) where rows = [(node, shared_count, jaccard)] ranked by Jaccard."""
        items = set().union(*(self.items_by_node[n] for n in matched))
        counts = collections.Counter()
        for i in items:
            counts.update(self.item_nodes[i])
        rows = [(n, c, c / (len(items) + self.freq[n] - c))
                for n, c in counts.items() if n not in matched and c >= min_shared]
        rows.sort(key=lambda r: (-r[2], -r[1]))
        return items, rows[:k]

    
    def describe(self, i, context_notices=None):
        r = self.records[i]
        title = str(r.get("Title"))[:90]
        url = r.get("Url") or ""

        notices = (context_notices or {}).get(id(r), [])
        note = ""

        if notices:
            note = "  [Historical Context: " + "; ".join(notices) + "]"
        return f"{title}{note}  {url}".rstrip()



# -------------------------------------------------------------
# NLTK NOUN DISCOVERY + CSV EXPORT

def suggest_nouns(records, limit=None, output_path=None):
    """Find candidate nouns, remove metadata noise, and export CSV."""

    import nltk
    import csv
    from collections import Counter, defaultdict
    from pathlib import Path

    try:
        nltk.data.find("taggers/averaged_perceptron_tagger_eng")
    except LookupError:
        nltk.download("averaged_perceptron_tagger_eng", quiet=True)

    # Reuse SubjectGraph's existing stoplist.
    stop = build_stoplist(records) | NOUN_NOISE

    counts = Counter()
    fields_found = defaultdict(set)
    examples = defaultdict(list)

    fields = (
        "Title",
        "Description",
        "Notes",
        "Subject_headings",
        "Subjects",
    )

    for record in records:

        title = str(record.get("Title") or "Untitled")

        for field in fields:
            for value in as_list(record.get(field)):

                tokens = nltk.wordpunct_tokenize(
                    str(value).lower()
                )

                tagged = nltk.pos_tag(tokens)

                for word, tag in tagged:

                    if tag not in ("NN", "NNS", "NNP", "NNPS"):
                        continue

                    if not word.isalpha() or len(word) < 3:
                        continue

                    key = canon(word)

                    if key in stop:
                        continue

                    counts[key] += 1
                    fields_found[key].add(field)

                    if title not in examples[key]:
                        if len(examples[key]) < 3:
                            examples[key].append(title)

    # Sort by frequency, highest first.
    results = counts.most_common(limit)

    if output_path is None:
        output_path = "noun_suggestions.csv"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "word",
                "frequency",
                "fields",
                "examples",
            ],
        )

        writer.writeheader()

        for word, count in results:
            writer.writerow({
                "word": word,
                "frequency": count,
                "fields": " | ".join(
                    sorted(fields_found[word])
                ),
                "examples": " || ".join(
                    examples[word]
                ),
            })

    print(f"\nFound {len(results)} candidate nouns.")
    print(f"CSV saved to: {output_path.resolve()}")

    return results


def print_noun_suggestions(records, limit=None):
    """Generate the noun discovery CSV."""

    output_path = (
        Path("data") / "noun_suggestions.csv"
    )

    return suggest_nouns(
        records,
        limit=limit,
        output_path=output_path,
    )



def load_records(path):
    """Load newline-delimited Library of Congress metadata records."""
    path = Path(path)
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_graph(records, kid_words_path=None, kid_mode=False):
    """Build the graph for one interface mode.

    Adult mode uses every input record. Kids mode filters records first and
    excludes vocabulary terms listed in the IGNORE section from graph nodes.
    """
    context_notices = {}
    visible_records = records

    if kid_mode:
        if kid_words_path is None:
            raise ValueError("kid_words_path is required in Kids Mode")
        kid_filter = KidFilter(kid_words_path)
        visible_records, context_notices = kid_filter.filter_records(records)
        stop = build_stoplist(visible_records) | kid_filter.ignore_terms
    else:
        stop = build_stoplist(visible_records)

    graph = SubjectGraph(visible_records, stop)
    return graph, context_notices


def kid_topic_nodes(graph, limit=1000):
    """Return the most frequent eligible topic nodes for Kids Mode."""
    return sorted(graph.freq, key=lambda node: (-graph.freq[node], graph.display[node]))[:limit]


def representative_record(graph, node):
    """Choose a digitized record with a preview image for a topic, if possible."""
    candidates = [graph.records[i] for i in graph.items_by_node.get(node, set())]

    def score(record):
        previews = as_list(record.get("Preview_url"))
        return (
            bool(record.get("Digitized")),
            bool(previews and previews[0]),
            bool(record.get("Title")),
            len(str(record.get("Description") or "")),
        )

    candidates.sort(key=score, reverse=True)
    return candidates[0] if candidates else None


def preview_url(record):
    """Return the first usable preview URL from a metadata record."""
    if not record:
        return None
    previews = as_list(record.get("Preview_url"))
    return str(previews[0]) if previews and previews[0] else None


def record_context_notices(record, context_notices):
    """Return context notices attached to a record in Kids Mode."""
    return (context_notices or {}).get(id(record), [])
