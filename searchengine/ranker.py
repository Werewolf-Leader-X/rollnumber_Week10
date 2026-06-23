"""
ranker.py — BM25 ranking with TF-IDF scoring.

BM25 formula:
    score(D, Q) = Σ IDF(qi) * [ tf(qi,D) * (k1+1) ] / [ tf(qi,D) + k1*(1 - b + b*|D|/avgdl) ]

Parameters:
    k1 = 1.5  (term frequency saturation)
    b  = 0.75 (document length normalisation)
"""

import math
from typing import NamedTuple

from .indexer import compute_idf, tokenize


# BM25 hyperparameters
K1 = 1.5
B = 0.75


class SearchResult(NamedTuple):
    doc_id: str
    title: str
    url: str
    summary: str
    score: float


def bm25_score(token: str, doc_id: str, index_data: dict) -> float:
    """Compute BM25 contribution of one token for one document."""
    meta = index_data["meta"]
    postings = index_data["index"].get(token, {})
    if doc_id not in postings:
        return 0.0

    tf = postings[doc_id]["tf"]
    doc_len = meta["doc_lengths"].get(doc_id, 0)
    avg_dl = meta["avg_doc_len"] or 1

    idf = compute_idf(token, index_data)
    numerator = tf * (K1 + 1)
    denominator = tf + K1 * (1 - B + B * doc_len / avg_dl)
    return idf * numerator / denominator


def rank(query_tokens: list[str], index_data: dict, top_n: int = 10) -> list[SearchResult]:
    """
    Score and rank documents for a list of query tokens using BM25.

    Returns the top_n results sorted by descending score.
    """
    meta = index_data["meta"]
    scores: dict[str, float] = {}

    for token in query_tokens:
        postings = index_data["index"].get(token, {})
        for doc_id in postings:
            scores[doc_id] = scores.get(doc_id, 0.0) + bm25_score(token, doc_id, index_data)

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    results = []
    for doc_id, score in ranked:
        results.append(SearchResult(
            doc_id=doc_id,
            title=meta["doc_titles"].get(doc_id, doc_id),
            url=meta["doc_urls"].get(doc_id, ""),
            summary=meta["doc_summaries"].get(doc_id, ""),
            score=round(score, 4),
        ))
    return results


def rank_phrase(phrase_tokens: list[str], index_data: dict, top_n: int = 10) -> list[SearchResult]:
    """
    Rank documents that contain the exact phrase (consecutive positions).
    Falls back to regular BM25 if no exact phrase matches exist.
    """
    if not phrase_tokens:
        return []

    index = index_data["index"]

    # Find candidate docs: must contain every token
    candidate_docs = None
    for token in phrase_tokens:
        postings = set(index.get(token, {}).keys())
        candidate_docs = postings if candidate_docs is None else candidate_docs & postings

    if not candidate_docs:
        return []

    phrase_docs = []
    for doc_id in candidate_docs:
        # Get positions for the first token
        positions_first = index[phrase_tokens[0]][doc_id]["positions"]
        for start_pos in positions_first:
            # Check that each subsequent token appears at start_pos + offset
            match = True
            for offset, token in enumerate(phrase_tokens[1:], 1):
                positions = index[token][doc_id]["positions"]
                if (start_pos + offset) not in positions:
                    match = False
                    break
            if match:
                phrase_docs.append(doc_id)
                break  # one phrase occurrence is enough per doc

    if phrase_docs:
        # Score phrase-matching docs with BM25 and boost them
        meta = index_data["meta"]
        scores = {}
        for doc_id in phrase_docs:
            s = sum(bm25_score(t, doc_id, index_data) for t in phrase_tokens)
            scores[doc_id] = s * 2.0  # phrase match boost

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return [
            SearchResult(
                doc_id=doc_id,
                title=meta["doc_titles"].get(doc_id, doc_id),
                url=meta["doc_urls"].get(doc_id, ""),
                summary=meta["doc_summaries"].get(doc_id, ""),
                score=round(score, 4),
            )
            for doc_id, score in ranked
        ]

    # Fallback: no exact phrase, return BM25 results
    return rank(phrase_tokens, index_data, top_n)
