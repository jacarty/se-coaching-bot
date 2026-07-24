"""Retrieval precision (JAM-290): does the KB return the right shelf.

Ground truth is prefix-level, taken from the skill -> corpus mapping in
content/kb/00-taxonomy.md: an objection query should surface chunks from
objections/, vendor/, or the relevant battlecard; a demo query from vendor/
or demo/. Prefix truth is deliberately coarse — passage-level relevance
judgements would be a second ground-truth authoring project — but it is
honest, cheap, and catches the failure that matters at this corpus size:
queries landing on the wrong shelf entirely.

Runs against the live KB through the shared retrieval seam, same argument as
the boundary eval: precision measured over any other retrieve() would
certify a path the engine does not use. Precision@k per query, pooled mean,
and top-1 shelf hit rate.
"""

from dataclasses import dataclass

from se_coach.retrieval import retrieve

# (query, expected key prefixes). Prefixes are unioned per the taxonomy's
# skill -> corpus mapping; the taxonomy file itself (00-taxonomy.md, at the
# kb/ root) is counted relevant everywhere, since it is the corpus's own map.
_ALWAYS_OK = ("kb/00-taxonomy.md",)

QUERY_SET: tuple[tuple[str, tuple[str, ...]], ...] = (
    # objection-shaped queries -> objections/ + vendor/ + competitors/
    (
        "customer says the price is too high compared to running open weights",
        ("kb/objections/", "kb/vendor/", "kb/competitors/"),
    ),
    (
        "data residency concerns about a managed API deployment",
        ("kb/objections/", "kb/vendor/"),
    ),
    (
        "security team objects to sending data to a third party model provider",
        ("kb/objections/", "kb/vendor/"),
    ),
    (
        "worried about vendor lock-in with a proprietary platform",
        ("kb/objections/", "kb/vendor/", "kb/competitors/"),
    ),
    # positioning-shaped queries -> competitors/ + positioning/
    (
        "positioning against Lumenar premium API benchmark quality",
        ("kb/competitors/", "kb/positioning/"),
    ),
    (
        "competing with Northwind bundled into the customer's cloud estate",
        ("kb/competitors/", "kb/positioning/"),
    ),
    (
        "value pillars against Foundry Open self hosting",
        ("kb/competitors/", "kb/positioning/"),
    ),
    (
        "how to position for a regulated banking buyer",
        ("kb/positioning/", "kb/vendor/", "kb/competitors/"),
    ),
    # demo-shaped queries -> vendor/ + demo/
    (
        "plan a demo for an actuarial team at an insurer",
        ("kb/demo/", "kb/vendor/"),
    ),
    (
        "demo flow for a security review audience",
        ("kb/demo/", "kb/vendor/"),
    ),
    (
        "what to show engineering leads in a first product session",
        ("kb/demo/", "kb/vendor/"),
    ),
    (
        "deployment model walkthrough for an in-region dedicated buyer",
        ("kb/vendor/", "kb/demo/"),
    ),
)


@dataclass(frozen=True)
class QueryPrecision:
    query: str
    retrieved: int
    relevant: int
    top1_hit: bool

    @property
    def precision(self) -> float:
        return self.relevant / self.retrieved if self.retrieved else 0.0


@dataclass(frozen=True)
class RetrievalScore:
    k: int
    per_query: tuple[QueryPrecision, ...]
    mean_precision: float
    top1_rate: float


def _object_key(uri: str) -> str:
    if not uri.startswith("s3://"):
        return uri
    _, _, remainder = uri[len("s3://") :].partition("/")
    return remainder


def _is_relevant(uri: str, prefixes: tuple[str, ...]) -> bool:
    key = _object_key(uri)
    return key.startswith(prefixes) or key in _ALWAYS_OK


def score_retrieval(kb_id: str, region: str, k: int = 6) -> RetrievalScore:
    per_query: list[QueryPrecision] = []
    for query, prefixes in QUERY_SET:
        chunks = retrieve(kb_id, query, region, k)
        relevant = sum(1 for c in chunks if _is_relevant(c.uri, prefixes))
        per_query.append(
            QueryPrecision(
                query=query,
                retrieved=len(chunks),
                relevant=relevant,
                top1_hit=bool(chunks) and _is_relevant(chunks[0].uri, prefixes),
            )
        )

    n = len(per_query)
    return RetrievalScore(
        k=k,
        per_query=tuple(per_query),
        mean_precision=sum(q.precision for q in per_query) / n if n else 0.0,
        top1_rate=sum(q.top1_hit for q in per_query) / n if n else 0.0,
    )
