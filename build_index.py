#!/usr/bin/env python3
"""
build_index.py
==============
Build the persistent inverted index from the corpus/ directory.

Run this ONCE before starting the search engine:

    python build_index.py

Reads every *.json file in corpus/, builds a TF-IDF-ready inverted
index, and writes it to index.json.  Subsequent calls to main.py load
index.json directly — no rebuilding.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wikisearch.indexer import build, CORPUS_DIR, INDEX_FILE


def main() -> None:
    corpus_dir = sys.argv[1] if len(sys.argv) > 1 else CORPUS_DIR
    index_file = sys.argv[2] if len(sys.argv) > 2 else INDEX_FILE

    print("=" * 50)
    print("  wikisearch  —  Index Builder")
    print("=" * 50)

    if not os.path.isdir(corpus_dir):
        print(f"\n[ERROR] corpus directory not found: {corpus_dir}")
        print("  Run:  python -c \"from wikisearch.fetcher import *; fetch_all(TOPICS)\"")
        sys.exit(1)

    n = sum(1 for f in os.listdir(corpus_dir) if f.endswith(".json"))
    print(f"\n  Corpus : {corpus_dir}  ({n} articles)")
    print(f"  Output : {index_file}\n")

    if n == 0:
        print("[ERROR] No articles found. Populate corpus/ first.")
        sys.exit(1)

    t0 = time.perf_counter()
    idx = build(corpus_dir=corpus_dir, index_file=index_file, verbose=True)
    elapsed = time.perf_counter() - t0

    print(f"\n  Done in {elapsed:.2f}s")
    print(f"  Documents    : {idx['stats']['total_docs']}")
    print(f"  Unique tokens: {len(idx['postings']):,}")
    print("\nIndex ready.  Start searching with:  python main.py\n")


if __name__ == "__main__":
    main()
