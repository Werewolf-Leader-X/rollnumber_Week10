"""
fetcher.py
----------
Downloads Wikipedia articles using the `wikipediaapi` library and
saves each one as a JSON file in the corpus directory.

Each saved file contains:
    title      : article title (str)
    content    : full plain-text content (str)
    summary    : first 600 characters of content (str)
    url        : canonical Wikipedia URL (str)
    categories : list of category names (list[str])
"""

import json
import os
import re
import time
import urllib.error

import wikipediaapi

CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "corpus")

# Wikipedia API client – identifies the bot politely
_wiki = wikipediaapi.Wikipedia(
    language="en",
    user_agent="wikisearch-capstone/1.0 (student project)",
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _slugify(title: str) -> str:
    """Turn an article title into a safe filename."""
    slug = re.sub(r'[\\/*?:"<>|]', "_", title).replace(" ", "_")
    return slug[:120] + ".json"


def _article_to_dict(page) -> dict:
    content = page.text.strip()
    content = re.sub(r"\n{3,}", "\n\n", content)
    return {
        "title": page.title,
        "content": content,
        "summary": content[:600].replace("\n", " "),
        "url": page.fullurl,
        "categories": list(page.categories.keys())[:20],
    }


# ── public API ────────────────────────────────────────────────────────────────

def fetch_and_save(title: str, corpus_dir: str = CORPUS_DIR) -> str | None:
    """
    Fetch one article and write it to corpus_dir.
    Returns the file path on success, None on failure.
    """
    os.makedirs(corpus_dir, exist_ok=True)
    page = _wiki.page(title)
    if not page.exists() or len(page.text) < 200:
        return None
    data = _article_to_dict(page)
    path = os.path.join(corpus_dir, _slugify(data["title"]))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return path


def fetch_all(titles: list[str], corpus_dir: str = CORPUS_DIR,
              delay: float = 1.0) -> list[str]:
    """
    Download every title in the list.
    Skips articles already present on disk.
    Returns list of paths that were saved this run.
    """
    os.makedirs(corpus_dir, exist_ok=True)
    existing = {f[:-5] for f in os.listdir(corpus_dir) if f.endswith(".json")}
    saved = []

    for i, title in enumerate(titles, 1):
        slug = _slugify(title)[:-5]          # without .json
        if slug in existing:
            print(f"  [{i}/{len(titles)}] skip (cached): {title}")
            continue

        print(f"  [{i}/{len(titles)}] fetching : {title}", end=" … ", flush=True)
        backoff = delay
        for attempt in range(6):
            try:
                path = fetch_and_save(title, corpus_dir)
                if path:
                    saved.append(path)
                    print("ok")
                else:
                    print("not found / too short")
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    print(f"rate-limited, waiting {backoff:.0f}s…", end=" ", flush=True)
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    print(f"HTTP error: {exc}")
                    break
            except Exception as exc:        # noqa: BLE001
                if "Expecting value" in str(exc) or "429" in str(exc):
                    print(f"rate-limited, waiting {backoff:.0f}s…", end=" ", flush=True)
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    print(f"error: {exc}")
                    break
        time.sleep(delay)

    return saved


# ── article list (62 topics) ──────────────────────────────────────────────────

TOPICS = [
    # Programming & CS
    "Python (programming language)", "Java (programming language)",
    "C++ ", "JavaScript", "Rust (programming language)",
    "Machine learning", "Deep learning", "Artificial intelligence",
    "Natural language processing", "Computer vision",
    "Algorithm", "Data structure", "Sorting algorithm",
    "Binary search algorithm", "Dynamic programming",
    "Computer science", "Operating system", "Linux kernel",
    "Object-oriented programming", "Functional programming",
    "Database", "SQL", "NoSQL", "Blockchain", "Cryptography",
    "Internet", "World Wide Web", "HTTP", "Cloud computing",
    # Mathematics
    "Calculus", "Linear algebra", "Probability theory",
    "Statistics", "Graph theory", "Number theory",
    "Boolean algebra", "Set theory", "Fourier transform",
    # Science
    "Quantum mechanics", "Theory of relativity",
    "Evolution", "DNA", "Photosynthesis", "Climate change",
    "Black hole", "Solar System", "Periodic table", "Thermodynamics",
    # History & Society
    "World War II", "Ancient Rome", "Renaissance",
    "Industrial Revolution", "French Revolution",
    "Cold War", "Space Race", "Ancient Egypt",
    # Arts & Humanities
    "William Shakespeare", "Leonardo da Vinci",
    "Ludwig van Beethoven", "Philosophy",
    "Democracy", "Economics", "Psychology", "Sociology",
]
