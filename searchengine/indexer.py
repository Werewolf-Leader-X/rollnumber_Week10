"""
indexer.py — Builds and loads a persistent inverted index.

Index structure (saved as JSON):
{
  "meta": {
      "num_docs": <int>,
      "avg_doc_len": <float>,
      "doc_lengths": { doc_id: token_count, ... },
      "doc_titles": { doc_id: title, ... },
      "doc_urls":   { doc_id: url, ... },
      "doc_summaries": { doc_id: summary, ... },
  },
  "index": {
      "token": {
          doc_id: {
              "tf": <int>,           # raw term frequency
              "positions": [<int>]   # token positions for phrase queries
          },
          ...
      },
      ...
  }
}
"""

import json
import os
import re
import math

DEFAULT_INDEX_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "index.json")
DEFAULT_CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "corpus")


# ---------------------------------------------------------------------------
# Tokenisation
# ---------------------------------------------------------------------------

def tokenize(text: str) -> list[str]:
    """
    Lowercase and split text into alphabetic tokens (no stop-word removal —
    keep it simple so phrase queries work without gaps).
    """
    return re.findall(r"[a-z]+", text.lower())


# ---------------------------------------------------------------------------
# Index builder
# ---------------------------------------------------------------------------

def load_corpus(corpus_dir: str = DEFAULT_CORPUS_DIR) -> list[dict]:
    """Load all JSON articles from corpus_dir."""
    articles = []
    for fname in sorted(os.listdir(corpus_dir)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(corpus_dir, fname)
        try:
            with open(fpath, encoding="utf-8") as f:
                article = json.load(f)
                # Ensure required fields exist
                if "title" not in article or "content" not in article:
                    continue
                article["_filename"] = fname
                articles.append(article)
        except (json.JSONDecodeError, OSError):
            pass
    return articles


def build_index(corpus_dir: str = DEFAULT_CORPUS_DIR,
                index_path: str = DEFAULT_INDEX_PATH,
                verbose: bool = True) -> dict:
    """
    Build an inverted index from the corpus and save it to disk.

    Returns the index dict.
    """
    articles = load_corpus(corpus_dir)
    if not articles:
        raise ValueError(f"No articles found in {corpus_dir}")

    if verbose:
        print(f"Building index from {len(articles)} articles ...")

    index: dict[str, dict] = {}          # token -> {doc_id -> {tf, positions}}
    doc_lengths: dict[str, int] = {}
    doc_titles: dict[str, str] = {}
    doc_urls: dict[str, str] = {}
    doc_summaries: dict[str, str] = {}

    for article in articles:
        doc_id = article["_filename"].replace(".json", "")
        text = article["title"] + " " + article["content"]
        tokens = tokenize(text)

        doc_lengths[doc_id] = len(tokens)
        doc_titles[doc_id] = article["title"]
        doc_urls[doc_id] = article.get("url", "")
        doc_summaries[doc_id] = article.get("summary", text[:300].replace("\n", " "))

        for pos, token in enumerate(tokens):
            if token not in index:
                index[token] = {}
            if doc_id not in index[token]:
                index[token][doc_id] = {"tf": 0, "positions": []}
            index[token][doc_id]["tf"] += 1
            index[token][doc_id]["positions"].append(pos)

    avg_doc_len = sum(doc_lengths.values()) / len(doc_lengths) if doc_lengths else 0

    full_index = {
        "meta": {
            "num_docs": len(articles),
            "avg_doc_len": avg_doc_len,
            "doc_lengths": doc_lengths,
            "doc_titles": doc_titles,
            "doc_urls": doc_urls,
            "doc_summaries": doc_summaries,
        },
        "index": index,
    }

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(full_index, f, ensure_ascii=False)

    if verbose:
        print(f"Index built: {len(index):,} unique tokens, saved to {index_path}")

    return full_index


# ---------------------------------------------------------------------------
# Index loader
# ---------------------------------------------------------------------------

def load_index(index_path: str = DEFAULT_INDEX_PATH) -> dict:
    """Load the pre-built index from disk."""
    if not os.path.exists(index_path):
        raise FileNotFoundError(
            f"Index file not found: {index_path}\n"
            "Run 'python build_index.py' first to generate it."
        )
    with open(index_path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# IDF helper (used by ranker, defined here to stay close to index structure)
# ---------------------------------------------------------------------------

def compute_idf(token: str, index_data: dict) -> float:
    """
    Compute IDF (Inverse Document Frequency) for a token.
    Uses the smoothed BM25 variant: log((N - df + 0.5) / (df + 0.5) + 1)
    """
    N = index_data["meta"]["num_docs"]
    postings = index_data["index"].get(token, {})
    df = len(postings)
    if df == 0:
        return 0.0
    return math.log((N - df + 0.5) / (df + 0.5) + 1)
