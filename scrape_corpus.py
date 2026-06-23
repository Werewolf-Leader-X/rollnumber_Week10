#!/usr/bin/env python3
"""
scrape_corpus.py — Populate the corpus/ directory with Wikipedia articles.

Run this ONCE before building the index:
    python scrape_corpus.py

This will fetch 60 diverse Wikipedia articles and save them as JSON files
in the corpus/ directory.  Expects a network connection.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from searchengine.scraper import scrape_articles, ARTICLE_TITLES, DEFAULT_CORPUS_DIR


def main():
    print(f"Scraping {len(ARTICLE_TITLES)} Wikipedia articles into {DEFAULT_CORPUS_DIR}/\n")
    saved = scrape_articles(ARTICLE_TITLES, corpus_dir=DEFAULT_CORPUS_DIR, delay=0.5, verbose=True)
    print(f"\n✓ Done. {len(saved)} articles saved to {DEFAULT_CORPUS_DIR}/")

    if len(saved) < 50:
        print(f"[WARNING] Only {len(saved)} articles saved (need ≥50). Check your network.")


if __name__ == "__main__":
    main()
