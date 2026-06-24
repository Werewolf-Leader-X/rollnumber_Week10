"""
indexer.py
----------
Builds a persistent, position-aware inverted index from a corpus of
JSON articles and saves it to a single index file on disk.

Index file schema (JSON)
------------------------
{
  "stats": {
      "total_docs"  : int,
      "avg_length"  : float,
      "doc_lengths" : { doc_id: int },
      "doc_meta"    : { doc_id: { "title", "url", "summary" } }
  },
  "postings": {
      "<token>": { "<doc_id>": { "tf": int, "pos": [int, …] } }
  }
}
"""

import json
import math
import os
import re

CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "corpus")
INDEX_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "index.json")


# ── tokeniser ─────────────────────────────────────────────────────────────────

def tokenise(text: str) -> list[str]:
    """Lowercase and extract alphabetic tokens only."""
    return re.findall(r"[a-z]+", text.lower())


# ── builder ───────────────────────────────────────────────────────────────────

def build(corpus_dir: str = CORPUS_DIR,
          index_file: str = INDEX_FILE,
          verbose: bool = True) -> dict:
    """
    Read every *.json file in corpus_dir, build the inverted index,
    write it to index_file, and return the index dict.
    """
    files = sorted(f for f in os.listdir(corpus_dir) if f.endswith(".json"))
    if not files:
        raise RuntimeError(f"No JSON files found in {corpus_dir}")

    if verbose:
        print(f"  Indexing {len(files)} documents …")

    postings: dict[str, dict] = {}
    doc_lengths: dict[str, int] = {}
    doc_meta: dict[str, dict] = {}

    for fname in files:
        doc_id = fname[:-5]                  # strip .json
        path = os.path.join(corpus_dir, fname)

        with open(path, encoding="utf-8") as fh:
            article = json.load(fh)

        title   = article.get("title", doc_id)
        content = article.get("content", "")
        tokens  = tokenise(title + " " + content)

        doc_lengths[doc_id] = len(tokens)
        doc_meta[doc_id] = {
            "title"  : title,
            "url"    : article.get("url", ""),
            "summary": article.get("summary", content[:300].replace("\n", " ")),
        }

        for pos, tok in enumerate(tokens):
            postings.setdefault(tok, {})
            postings[tok].setdefault(doc_id, {"tf": 0, "pos": []})
            postings[tok][doc_id]["tf"]  += 1
            postings[tok][doc_id]["pos"].append(pos)

    total = len(files)
    avg_len = sum(doc_lengths.values()) / total if total else 0.0

    index = {
        "stats": {
            "total_docs" : total,
            "avg_length" : avg_len,
            "doc_lengths": doc_lengths,
            "doc_meta"   : doc_meta,
        },
        "postings": postings,
    }

    with open(index_file, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False)

    if verbose:
        print(f"  {len(postings):,} unique tokens indexed.")
        print(f"  Saved → {index_file}")

    return index


# ── loader ────────────────────────────────────────────────────────────────────

def load(index_file: str = INDEX_FILE) -> dict:
    """Load and return the index dict from disk."""
    if not os.path.isfile(index_file):
        raise FileNotFoundError(
            f"Index not found: {index_file}\n"
            "Run  python build_index.py  first."
        )
    with open(index_file, encoding="utf-8") as fh:
        return json.load(fh)


# ── IDF helper ────────────────────────────────────────────────────────────────

def idf(token: str, index: dict) -> float:
    """Smooth IDF: log((N - df + 0.5) / (df + 0.5) + 1)"""
    N  = index["stats"]["total_docs"]
    df = len(index["postings"].get(token, {}))
    if df == 0:
        return 0.0
    return math.log((N - df + 0.5) / (df + 0.5) + 1.0)
