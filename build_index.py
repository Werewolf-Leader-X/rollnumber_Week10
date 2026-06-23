#!/usr/bin/env python3
"""
build_index.py — Build the inverted index from the corpus/ directory.

Run this ONCE after populating the corpus:
    python build_index.py

The output is saved to index.json in the project root.
"""

import os
import sys
import time

# Make sure the package is importable when run from the project root
sys.path.insert(0, os.path.dirname(__file__))

from searchengine.indexer import build_index, DEFAULT_CORPUS_DIR, DEFAULT_INDEX_PATH


def main():
    corpus_dir = DEFAULT_CORPUS_DIR
    index_path = DEFAULT_INDEX_PATH

    # Allow optional overrides via CLI args
    if len(sys.argv) >= 2:
        corpus_dir = sys.argv[1]
    if len(sys.argv) >= 3:
        index_path = sys.argv[2]

    if not os.path.isdir(corpus_dir):
        print(f"[ERROR] Corpus directory not found: {corpus_dir}")
        print("Run the scraper first:  python -c \"from searchengine.scraper import *; scrape_articles(ARTICLE_TITLES)\"")
        sys.exit(1)

    json_files = [f for f in os.listdir(corpus_dir) if f.endswith(".json")]
    print(f"Found {len(json_files)} article(s) in {corpus_dir}")

    if len(json_files) < 1:
        print("[ERROR] Corpus is empty. Populate corpus/ before building the index.")
        sys.exit(1)

    start = time.time()
    try:
        idx = build_index(corpus_dir=corpus_dir, index_path=index_path, verbose=True)
    except Exception as exc:
        print(f"[ERROR] Failed to build index: {exc}")
        sys.exit(1)

    elapsed = time.time() - start
    num_tokens = len(idx["index"])
    num_docs   = idx["meta"]["num_docs"]

    print(f"\n✓ Index complete in {elapsed:.2f}s")
    print(f"  Documents : {num_docs}")
    print(f"  Unique tokens : {num_tokens:,}")
    print(f"  Saved to  : {index_path}")


if __name__ == "__main__":
    main()
