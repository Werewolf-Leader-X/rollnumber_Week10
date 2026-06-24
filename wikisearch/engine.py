"""
engine.py
---------
SearchEngine — the single object the CLI talks to.

Loads the index once at startup.  All search calls go through here.
"""

from __future__ import annotations

from .indexer  import load, INDEX_FILE
from .scorer   import score_documents, score_phrase, Result
from .parser   import parse, did_you_mean, suggest_terms, Query


class SearchEngine:
    """
    Facade over the index, scorer, and query parser.

    >>> engine = SearchEngine()
    >>> results = engine.search("quantum mechanics")
    """

    def __init__(self, index_file: str = INDEX_FILE) -> None:
        self._index = load(index_file)

    # ── properties ────────────────────────────────────────────────────────

    @property
    def num_docs(self) -> int:
        return self._index["stats"]["total_docs"]

    @property
    def vocab_size(self) -> int:
        return len(self._index["postings"])

    # ── search ────────────────────────────────────────────────────────────

    def search(self, raw: str, top_n: int = 10) -> list[Result]:
        """
        Parse and execute a query.  Returns ranked results.
        Handles: normal, phrase, AND / OR / NOT boolean.
        """
        q = parse(raw)

        if not q.all_positive_tokens and not q.phrase:
            return []

        if q.is_phrase:
            results = score_phrase(q.phrase, self._index, top_n * 2)
            # Extra non-phrase tokens boost scores further
            if q.must:
                extra = score_documents(q.must, self._index, top_n * 2)
                results = _merge(results, extra)

        elif q.kind == "boolean" and q.should:
            results = []
            for group in q.should:
                results = _merge(results, score_documents(group, self._index, top_n))

        else:
            results = score_documents(q.must, self._index, top_n * 2)

        # Apply NOT filter
        if q.exclude:
            excluded = self._excluded_docs(q.exclude)
            results  = [r for r in results if r.doc_id not in excluded]

        # Re-rank and trim
        results = sorted(results, key=lambda r: r.score, reverse=True)[:top_n]
        # Re-number ranks after filtering
        return [r._replace(rank=i) for i, r in enumerate(results, 1)]

    def did_you_mean(self, raw: str) -> dict[str, str | None]:
        q = parse(raw)
        return did_you_mean(q.all_positive_tokens + q.exclude, self._index)

    def autocomplete(self, prefix: str, n: int = 6) -> list[str]:
        return suggest_terms(prefix, self._index, n)

    # ── private ───────────────────────────────────────────────────────────

    def _excluded_docs(self, tokens: list[str]) -> set[str]:
        out: set[str] = set()
        for tok in tokens:
            out.update(self._index["postings"].get(tok, {}).keys())
        return out


# ── merge helper ──────────────────────────────────────────────────────────────

def _merge(a: list[Result], b: list[Result]) -> list[Result]:
    """Combine two result lists, summing scores for shared doc_ids."""
    scores: dict[str, float] = {}
    meta:   dict[str, Result] = {}
    for r in a + b:
        scores[r.doc_id] = scores.get(r.doc_id, 0.0) + r.score
        meta.setdefault(r.doc_id, r)
    merged = [
        meta[d]._replace(score=round(s, 4))
        for d, s in scores.items()
    ]
    return sorted(merged, key=lambda r: r.score, reverse=True)
