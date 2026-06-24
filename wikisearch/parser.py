"""
parser.py
---------
Parses a raw query string into structured form.

Supported syntax
----------------
  normal multi-word     : quantum mechanics
  phrase (quoted)       : "quantum mechanics"
  boolean AND           : quantum AND mechanics
  boolean OR            : python OR java
  boolean NOT           : python NOT java
  mixed                 : "deep learning" AND python NOT java

Also provides:
  - did_you_mean()   fuzzy spelling suggestions
  - suggest_terms()  prefix-based autocomplete
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from .indexer import tokenise


@dataclass
class Query:
    raw        : str
    kind       : str = "normal"        # normal | phrase | boolean
    must       : list[str] = field(default_factory=list)   # required tokens
    should     : list[list[str]] = field(default_factory=list)  # OR groups
    exclude    : list[str] = field(default_factory=list)   # NOT tokens
    phrase     : list[str] = field(default_factory=list)   # phrase tokens
    is_phrase  : bool = False

    @property
    def all_positive_tokens(self) -> list[str]:
        """Every token that should boost relevance (not negated)."""
        flat = list(self.must)
        for grp in self.should:
            flat.extend(grp)
        flat.extend(self.phrase)
        return flat


_RE_PHRASE = re.compile(r'"([^"]+)"')
_RE_AND    = re.compile(r'\bAND\b')
_RE_OR     = re.compile(r'\bOR\b')
_RE_NOT    = re.compile(r'\bNOT\b')


def parse(raw: str) -> Query:
    """Convert a raw string into a Query object."""
    q = Query(raw=raw)

    # ── phrase ───────────────────────────────────────────────────────────
    m = _RE_PHRASE.search(raw)
    if m:
        q.kind     = "phrase"
        q.is_phrase = True
        q.phrase   = tokenise(m.group(1))
        remainder  = _RE_PHRASE.sub("", raw).strip()
        q.must     = tokenise(remainder)
        return q

    # ── boolean ──────────────────────────────────────────────────────────
    has_or  = bool(_RE_OR.search(raw))
    has_and = bool(_RE_AND.search(raw))
    has_not = bool(_RE_NOT.search(raw))

    if has_or:
        q.kind   = "boolean"
        parts    = _RE_OR.split(raw)
        q.should = [tokenise(p) for p in parts if tokenise(p)]
        return q

    if has_and or has_not:
        q.kind = "boolean"
        not_split = _RE_NOT.split(raw)
        positive  = not_split[0]
        if has_and:
            and_parts = _RE_AND.split(positive)
            q.must = [t for p in and_parts for t in tokenise(p)]
        else:
            q.must = tokenise(positive)
        if len(not_split) > 1:
            q.exclude = [t for p in not_split[1:] for t in tokenise(p)]
        return q

    # ── normal ───────────────────────────────────────────────────────────
    q.kind = "normal"
    q.must = tokenise(raw)
    return q


# ── spelling suggestions ──────────────────────────────────────────────────────

def did_you_mean(tokens: list[str], index: dict) -> dict[str, str | None]:
    """
    For each token absent from the index vocabulary, find the
    closest known token (cutoff 0.75).
    """
    vocab = list(index["postings"].keys())
    out: dict[str, str | None] = {}
    for tok in tokens:
        if tok not in index["postings"]:
            hits = get_close_matches(tok, vocab, n=1, cutoff=0.75)
            out[tok] = hits[0] if hits else None
    return out


# ── autocomplete ──────────────────────────────────────────────────────────────

def suggest_terms(prefix: str, index: dict, n: int = 6) -> list[str]:
    """Return index tokens starting with prefix, sorted by doc frequency."""
    p = prefix.lower().strip()
    if not p:
        return []
    matches = [t for t in index["postings"] if t.startswith(p)]
    matches.sort(key=lambda t: len(index["postings"][t]), reverse=True)
    return matches[:n]
