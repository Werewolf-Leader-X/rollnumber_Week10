"""
scraper.py — Wikipedia article scraper using the MediaWiki API.

Fetches article title, content, summary, categories, and URL,
then saves each article as a JSON file in the corpus directory.
"""

import json
import os
import time
import re
import urllib.request
import urllib.parse
import urllib.error


WIKI_API = "https://en.wikipedia.org/w/api.php"
DEFAULT_CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "corpus")


def _api_get(params: dict) -> dict:
    """Make a GET request to the Wikipedia API and return parsed JSON."""
    params["format"] = "json"
    query_string = urllib.parse.urlencode(params)
    url = f"{WIKI_API}?{query_string}"
    req = urllib.request.Request(url, headers={"User-Agent": "WikiSearchEngine/1.0 (capstone project)"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_article(title: str) -> dict | None:
    """
    Fetch a single Wikipedia article by title.

    Returns a dict with keys: title, content, summary, categories, url
    or None if the article could not be fetched.
    """
    # Get plain-text extract
    data = _api_get({
        "action": "query",
        "titles": title,
        "prop": "extracts|categories|info",
        "explaintext": True,
        "exsectionformat": "plain",
        "cllimit": "20",
        "inprop": "url",
        "redirects": True,
    })

    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()))

    if "missing" in page:
        return None

    raw_content = page.get("extract", "")
    # Clean up excessive whitespace
    content = re.sub(r"\n{3,}", "\n\n", raw_content).strip()

    categories = [
        c["title"].replace("Category:", "")
        for c in page.get("categories", [])
    ]

    return {
        "title": page.get("title", title),
        "content": content,
        "summary": content[:500].replace("\n", " ").strip(),
        "categories": categories,
        "url": page.get("fullurl", f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title)}"),
        "pageid": page.get("pageid"),
    }


def _safe_filename(title: str) -> str:
    """Convert an article title to a safe filename."""
    safe = re.sub(r'[\\/*?:"<>|]', "_", title)
    safe = safe.replace(" ", "_")
    return safe[:120] + ".json"


def save_article(article: dict, corpus_dir: str = DEFAULT_CORPUS_DIR) -> str:
    """Save an article dict as a JSON file. Returns the file path."""
    os.makedirs(corpus_dir, exist_ok=True)
    filename = _safe_filename(article["title"])
    filepath = os.path.join(corpus_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(article, f, ensure_ascii=False, indent=2)
    return filepath


def scrape_articles(titles: list[str], corpus_dir: str = DEFAULT_CORPUS_DIR,
                    delay: float = 1.5, verbose: bool = True) -> list[str]:
    """
    Scrape a list of Wikipedia article titles and save them to corpus_dir.

    Handles HTTP 429 (rate limiting) with exponential back-off.

    Args:
        titles:     List of Wikipedia article titles to fetch.
        corpus_dir: Directory to save JSON files.
        delay:      Base seconds to wait between requests.
        verbose:    Print progress to stdout.

    Returns:
        List of file paths that were successfully saved.
    """
    saved = []
    for i, title in enumerate(titles, 1):
        if verbose:
            print(f"  [{i}/{len(titles)}] Fetching: {title}", end=" ... ", flush=True)

        # Retry loop with exponential back-off for rate limiting
        backoff = delay
        for attempt in range(5):
            try:
                article = fetch_article(title)
                if article and len(article["content"]) > 100:
                    path = save_article(article, corpus_dir)
                    saved.append(path)
                    if verbose:
                        print(f"saved ({len(article['content'])} chars)")
                else:
                    if verbose:
                        print("skipped (empty or missing)")
                break  # success
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    wait = backoff * (2 ** attempt)
                    if verbose:
                        print(f"rate limited, waiting {wait:.0f}s ...", end=" ", flush=True)
                    time.sleep(wait)
                    # continue retry loop
                else:
                    if verbose:
                        print(f"ERROR: {exc}")
                    break
            except Exception as exc:  # noqa: BLE001
                if verbose:
                    print(f"ERROR: {exc}")
                break

        time.sleep(delay)
    return saved


# ---------------------------------------------------------------------------
# Predefined list of 60 diverse Wikipedia topics for the corpus
# ---------------------------------------------------------------------------
ARTICLE_TITLES = [
    # Computer Science & Programming
    "Python (programming language)",
    "Machine learning",
    "Artificial intelligence",
    "Deep learning",
    "Natural language processing",
    "Algorithm",
    "Data structure",
    "Computer science",
    "Object-oriented programming",
    "Functional programming",
    "Database",
    "SQL",
    "NoSQL",
    "Internet",
    "World Wide Web",
    "HTTP",
    "Cryptography",
    "Blockchain",
    "Operating system",
    "Linux",
    # Mathematics
    "Calculus",
    "Linear algebra",
    "Probability theory",
    "Statistics",
    "Graph theory",
    "Number theory",
    "Euclidean geometry",
    "Set theory",
    "Boolean algebra",
    "Fourier transform",
    # Science
    "Quantum mechanics",
    "Theory of relativity",
    "Evolution",
    "DNA",
    "Photosynthesis",
    "Climate change",
    "Black hole",
    "Solar System",
    "Periodic table",
    "Thermodynamics",
    # History & Culture
    "World War II",
    "Ancient Rome",
    "Renaissance",
    "Industrial Revolution",
    "French Revolution",
    "Silk Road",
    "Ancient Egypt",
    "Byzantine Empire",
    "Cold War",
    "Space Race",
    # Arts & Literature
    "William Shakespeare",
    "Leonardo da Vinci",
    "Ludwig van Beethoven",
    "The Beatles",
    "Cinema",
    "Philosophy",
    "Democracy",
    "Economics",
    "Psychology",
    "Sociology",
]
