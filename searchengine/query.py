"""
query.py — Query parsing and processing.

Supports:
  - Plain multi-word queries        : python machine learning
  - Boolean AND                     : python AND machine learning
  - Boolean OR                      : python OR java
  - Boolean NOT                     : python NOT java
  - Phrase queries (quoted strings) : "machine learning"
  - Mixed                           : "machine learning" AND python

Also provides fuzzy "did you mean?" suggestions for misspelled tokens.
"""

import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from .indexer import tokenize


@dataclass
class ParsedQuery:
    """Structured representation of a user query."""
    raw: str
    mode: str = "standard"          # "standard" | "boolean" | "phrase"
    tokens: list[str] = field(default_factory=list)          # for standard / AND terms
    or_groups: list[list[str]] = field(default_factory=list) # for OR queries
    not_tokens: list[str] = field(default_factory=list)      # tokens to exclude
    phrase: list[str] = field(default_factory=list)          # phrase token sequence
    is_phrase: bool = False


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

_BOOL_AND = re.compile(r'\bAND\b')
_BOOL_OR  = re.compile(r'\bOR\b')
_BOOL_NOT = re.compile(r'\bNOT\b')
_PHRASE   = re.compile(r'"([^"]+)"')


def parse_query(raw: str) -> ParsedQuery:
    """Parse a raw query string into a ParsedQuery."""
    pq = ParsedQuery(raw=raw)

    # --- Phrase query? ---
    phrase_match = _PHRASE.search(raw)
    if phrase_match:
        pq.is_phrase = True
        pq.phrase = tokenize(phrase_match.group(1))
        # Also pick up any tokens outside the quotes
        outside = _PHRASE.sub("", raw)
        pq.tokens = tokenize(outside)
        pq.mode = "phrase"
        return pq

    # --- Boolean query? ---
    has_and = bool(_BOOL_AND.search(raw))
    has_or  = bool(_BOOL_OR.search(raw))
    has_not = bool(_BOOL_NOT.search(raw))

    if has_or:
        pq.mode = "boolean"
        parts = _BOOL_OR.split(raw)
        pq.or_groups = [tokenize(p) for p in parts]
        pq.tokens = [t for g in pq.or_groups for t in g]
        return pq

    if has_and or has_not:
        pq.mode = "boolean"
        # Split on NOT first to capture exclusions
        not_parts = _BOOL_NOT.split(raw)
        positive_text = not_parts[0]
        if has_and:
            and_parts = _BOOL_AND.split(positive_text)
            pq.tokens = [t for p in and_parts for t in tokenize(p)]
        else:
            pq.tokens = tokenize(positive_text)
        if len(not_parts) > 1:
            pq.not_tokens = [t for p in not_parts[1:] for t in tokenize(p)]
        return pq

    # --- Standard multi-word query ---
    pq.mode = "standard"
    pq.tokens = tokenize(raw)
    return pq


# ---------------------------------------------------------------------------
# Boolean filtering
# ---------------------------------------------------------------------------

def apply_boolean_not(results, not_tokens: list[str], index_data: dict):
    """Remove documents that contain any NOT token."""
    if not not_tokens:
        return results
    excluded_docs: set[str] = set()
    for token in not_tokens:
        excluded_docs.update(index_data["index"].get(token, {}).keys())
    return [r for r in results if r.doc_id not in excluded_docs]


def intersect_results(results_a, results_b):
    """AND: keep only docs present in both result lists (by doc_id)."""
    ids_b = {r.doc_id for r in results_b}
    return [r for r in results_a if r.doc_id in ids_b]


# ---------------------------------------------------------------------------
# Fuzzy "did you mean?" suggestions
# ---------------------------------------------------------------------------

def suggest_corrections(tokens: list[str], index_data: dict, n: int = 1) -> dict[str, str | None]:
    """
    For each token not found in the index, suggest the closest known token.

    Returns a dict mapping unknown_token -> suggestion (or None if no good match).
    """
    vocabulary = list(index_data["index"].keys())
    suggestions = {}
    for token in tokens:
        if token not in index_data["index"]:
            matches = get_close_matches(token, vocabulary, n=n, cutoff=0.75)
            suggestions[token] = matches[0] if matches else None
    return suggestions


# ---------------------------------------------------------------------------
# Autocomplete
# ---------------------------------------------------------------------------

def autocomplete(prefix: str, index_data: dict, top_n: int = 5) -> list[str]:
    """Return index tokens that start with the given prefix."""
    prefix = prefix.lower().strip()
    if not prefix:
        return []
    matches = [t for t in index_data["index"] if t.startswith(prefix)]
    # Sort by document frequency (most common first)
    matches.sort(key=lambda t: len(index_data["index"][t]), reverse=True)
    return matches[:top_n]
