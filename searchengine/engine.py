"""
engine.py — Top-level SearchEngine facade.

Ties together indexer, ranker, and query parser into a single object.
"""

from .indexer import load_index, DEFAULT_INDEX_PATH
from .ranker import rank, rank_phrase, SearchResult
from .query import (
    parse_query, ParsedQuery,
    apply_boolean_not, intersect_results,
    suggest_corrections, autocomplete,
)


class SearchEngine:
    """
    High-level search engine over a pre-built inverted index.

    Usage:
        engine = SearchEngine()
        results = engine.search("machine learning")
        for r in results:
            print(r.title, r.score)
    """

    def __init__(self, index_path: str = DEFAULT_INDEX_PATH):
        self._index_data = load_index(index_path)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def num_docs(self) -> int:
        return self._index_data["meta"]["num_docs"]

    def search(self, raw_query: str, top_n: int = 10) -> list[SearchResult]:
        """
        Parse and execute a query. Supports:
          - Plain multi-word
          - Phrase queries ("...")
          - Boolean AND / OR / NOT
        """
        pq = parse_query(raw_query)

        if not pq.tokens and not pq.phrase:
            return []

        # --- Phrase query ---
        if pq.is_phrase:
            results = rank_phrase(pq.phrase, self._index_data, top_n=top_n * 2)
            # Also factor in any extra tokens outside the phrase
            if pq.tokens:
                extra = rank(pq.tokens, self._index_data, top_n=top_n * 2)
                results = _merge_results(results, extra)
            results = apply_boolean_not(results, pq.not_tokens, self._index_data)
            return results[:top_n]

        # --- Boolean OR ---
        if pq.mode == "boolean" and pq.or_groups:
            merged: list[SearchResult] = []
            for group_tokens in pq.or_groups:
                if group_tokens:
                    merged = _merge_results(merged, rank(group_tokens, self._index_data, top_n))
            merged = apply_boolean_not(merged, pq.not_tokens, self._index_data)
            return merged[:top_n]

        # --- Boolean AND / Standard ---
        results = rank(pq.tokens, self._index_data, top_n=top_n * 2)
        results = apply_boolean_not(results, pq.not_tokens, self._index_data)
        return results[:top_n]

    def did_you_mean(self, raw_query: str) -> dict[str, str | None]:
        """Return spelling suggestions for unknown tokens in the query."""
        pq = parse_query(raw_query)
        all_tokens = pq.tokens + pq.phrase + pq.not_tokens
        return suggest_corrections(all_tokens, self._index_data)

    def autocomplete(self, prefix: str, top_n: int = 5) -> list[str]:
        """Return token completions for a given prefix."""
        return autocomplete(prefix, self._index_data, top_n)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _merge_results(a: list[SearchResult], b: list[SearchResult]) -> list[SearchResult]:
    """
    Merge two result lists, combining scores for shared doc_ids,
    then re-sort by score descending.
    """
    scores: dict[str, float] = {}
    meta: dict[str, SearchResult] = {}
    for r in a + b:
        scores[r.doc_id] = scores.get(r.doc_id, 0.0) + r.score
        if r.doc_id not in meta:
            meta[r.doc_id] = r
    merged = [
        SearchResult(
            doc_id=doc_id,
            title=meta[doc_id].title,
            url=meta[doc_id].url,
            summary=meta[doc_id].summary,
            score=round(total, 4),
        )
        for doc_id, total in scores.items()
    ]
    merged.sort(key=lambda r: r.score, reverse=True)
    return merged
