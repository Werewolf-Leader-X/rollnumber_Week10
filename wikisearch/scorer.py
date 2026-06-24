"""
scorer.py
---------
Ranks documents against a list of query tokens using TF-IDF scoring.

score(doc, query) = Σ  tf(t, doc) * idf(t, corpus)

The raw term frequency is used directly (frequency-based ranking as
allowed by the spec).  Results are returned as a sorted list of
Result named-tuples, highest score first.
"""

from __future__ import annotations

from typing import NamedTuple

from .indexer import idf, tokenise


class Result(NamedTuple):
    rank    : int
    doc_id  : str
    title   : str
    url     : str
    summary : str
    score   : float


def score_documents(tokens: list[str], index: dict,
                    top_n: int = 10) -> list[Result]:
    """
    Compute TF-IDF scores for every document that contains at least
    one of the query tokens.  Return the top_n results.
    """
    postings  = index["postings"]
    doc_meta  = index["stats"]["doc_meta"]
    raw: dict[str, float] = {}

    for tok in tokens:
        tok_idf = idf(tok, index)
        for doc_id, data in postings.get(tok, {}).items():
            tf = data["tf"]
            raw[doc_id] = raw.get(doc_id, 0.0) + tf * tok_idf

    ranked = sorted(raw.items(), key=lambda kv: kv[1], reverse=True)[:top_n]

    results = []
    for position, (doc_id, sc) in enumerate(ranked, 1):
        meta = doc_meta.get(doc_id, {})
        results.append(Result(
            rank    = position,
            doc_id  = doc_id,
            title   = meta.get("title", doc_id),
            url     = meta.get("url", ""),
            summary = meta.get("summary", ""),
            score   = round(sc, 4),
        ))
    return results


def score_phrase(phrase_tokens: list[str], index: dict,
                 top_n: int = 10) -> list[Result]:
    """
    Phrase search: only return docs where all tokens appear as
    consecutive positions.  Falls back to normal TF-IDF when no
    phrase match is found.
    """
    if not phrase_tokens:
        return []

    postings = index["postings"]

    # Candidate docs must contain every token
    candidates: set[str] | None = None
    for tok in phrase_tokens:
        present = set(postings.get(tok, {}).keys())
        candidates = present if candidates is None else candidates & present

    if not candidates:
        return score_documents(phrase_tokens, index, top_n)

    phrase_hits: list[str] = []
    for doc_id in candidates:
        starts = postings[phrase_tokens[0]][doc_id]["pos"]
        for s in starts:
            if all(
                (s + offset) in postings[phrase_tokens[offset]][doc_id]["pos"]
                for offset in range(1, len(phrase_tokens))
            ):
                phrase_hits.append(doc_id)
                break

    if not phrase_hits:
        return score_documents(phrase_tokens, index, top_n)

    # Score phrase-matched docs and apply a 2× boost
    doc_meta = index["stats"]["doc_meta"]
    raw: dict[str, float] = {}
    for doc_id in phrase_hits:
        for tok in phrase_tokens:
            tf = postings[tok].get(doc_id, {}).get("tf", 0)
            raw[doc_id] = raw.get(doc_id, 0.0) + tf * idf(tok, index)

    ranked = sorted(raw.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    results = []
    for position, (doc_id, sc) in enumerate(ranked, 1):
        meta = doc_meta.get(doc_id, {})
        results.append(Result(
            rank    = position,
            doc_id  = doc_id,
            title   = meta.get("title", doc_id),
            url     = meta.get("url", ""),
            summary = meta.get("summary", ""),
            score   = round(sc * 2.0, 4),    # phrase boost
        ))
    return results
