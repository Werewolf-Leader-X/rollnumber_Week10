#!/usr/bin/env python3
"""Fetch only the articles not yet in corpus/."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))

from searchengine.scraper import scrape_articles, DEFAULT_CORPUS_DIR

REMAINING = [
    "Database", "SQL", "NoSQL", "Internet", "World Wide Web",
    "HTTP", "Cryptography", "Blockchain", "Operating system", "Linux",
    "Calculus", "Linear algebra", "Probability theory", "Statistics",
    "Graph theory", "Number theory", "Euclidean geometry", "Set theory",
    "Boolean algebra", "Thermodynamics", "World War II", "Ancient Rome",
    "Renaissance", "Industrial Revolution", "French Revolution", "Silk Road",
    "Ancient Egypt", "Byzantine Empire", "Cold War", "Space Race",
    "William Shakespeare", "Leonardo da Vinci", "Ludwig van Beethoven",
    "The Beatles", "Cinema", "Philosophy", "Democracy", "Economics",
    "Psychology", "Sociology",
]

existing = {f.replace(".json","").replace("_"," ").lower()
            for f in os.listdir(DEFAULT_CORPUS_DIR) if f.endswith(".json")}

todo = [t for t in REMAINING if t.replace("_"," ").lower() not in existing]
print(f"Need to fetch {len(todo)} more articles (have {len(existing)} already).\n")
saved = scrape_articles(todo, delay=2.0, verbose=True)
print(f"\nDone. {len(saved)} new articles saved.")
