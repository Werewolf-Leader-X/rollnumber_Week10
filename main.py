#!/usr/bin/env python3
"""
main.py — Interactive CLI for the Intelligent Wikipedia Search Engine.

Usage:
    python main.py                  # interactive mode
    python main.py --query "python" # single query mode (for scripting)
    python main.py --top 5          # show top 5 results (default: 10)

Query syntax supported:
    python machine learning         → standard multi-word search
    "machine learning"              → phrase search
    python AND programming          → boolean AND
    python OR java                  → boolean OR
    python NOT java                 → boolean NOT
"""

import os
import sys
import argparse
import textwrap

sys.path.insert(0, os.path.dirname(__file__))

from searchengine.engine import SearchEngine
from searchengine.indexer import DEFAULT_INDEX_PATH


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[36m"
YELLOW = "\033[33m"
GREEN  = "\033[32m"
DIM    = "\033[2m"
RED    = "\033[31m"

def _supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

USE_COLOR = _supports_color()

def _c(code: str, text: str) -> str:
    return f"{code}{text}{RESET}" if USE_COLOR else text


def print_banner():
    banner = r"""
  ____        _ __   ___    ___
 / ___|  ___ | '_ \ / _ \  |_ _|  __ _  _ __
 \___ \ / _ \| |_) | | | |  | |  / _` || '_ \
  ___) |  __/| |_) | |_| |  | | | (_| || | | |
 |____/ \___||_.__/ \___/  |___| \__, ||_| |_|
  Wikipedia Search Engine         |___/  v1.0
"""
    print(_c(CYAN, banner))


def print_results(results, query: str):
    if not results:
        print(_c(YELLOW, "\n  No results found for: ") + repr(query))
        return

    print(_c(BOLD, f"\n  Top {len(results)} result(s) for: ") + _c(CYAN, repr(query)))
    print("  " + "─" * 60)

    for i, r in enumerate(results, 1):
        score_bar = "█" * min(int(r.score * 2), 20)
        print(f"\n  {_c(BOLD, str(i) + '.')} {_c(GREEN, r.title)}")
        print(f"     Score : {_c(YELLOW, f'{r.score:.4f}')}  {_c(DIM, score_bar)}")
        if r.url:
            print(f"     URL   : {_c(DIM, r.url)}")
        if r.summary:
            wrapped = textwrap.fill(r.summary[:250], width=70,
                                    initial_indent="     ", subsequent_indent="     ")
            print(_c(DIM, wrapped))

    print()


def print_suggestions(suggestions: dict):
    """Print 'did you mean?' suggestions."""
    for token, suggestion in suggestions.items():
        if suggestion:
            print(_c(YELLOW, f"  Did you mean '{suggestion}' instead of '{token}'?"))


def print_help():
    help_text = """
  Query Syntax:
    python machine learning         Standard multi-word search
    "machine learning"              Phrase search (exact order)
    python AND programming          Both terms must appear
    python OR java                  Either term may appear
    python NOT java                 Exclude documents with 'java'

  Commands:
    help        Show this help message
    quit / exit Exit the search engine
"""
    print(_c(CYAN, help_text))


# ---------------------------------------------------------------------------
# Interactive loop
# ---------------------------------------------------------------------------

def interactive_loop(engine: SearchEngine, top_n: int):
    print_banner()
    print(f"  Loaded {engine.num_docs} articles.  Type 'help' for query syntax.\n")

    while True:
        try:
            raw = input(_c(BOLD, "  Search > ")).strip()
        except (EOFError, KeyboardInterrupt):
            print(_c(DIM, "\n  Goodbye!"))
            break

        if not raw:
            continue

        lower = raw.lower()
        if lower in ("quit", "exit", "q"):
            print(_c(DIM, "  Goodbye!"))
            break
        if lower == "help":
            print_help()
            continue

        results = engine.search(raw, top_n=top_n)
        print_results(results, raw)

        # Did you mean? — only suggest if results were sparse
        if len(results) < 3:
            suggestions = engine.did_you_mean(raw)
            print_suggestions(suggestions)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Intelligent Wikipedia Search Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              python main.py
              python main.py --query "machine learning"
              python main.py --query "python AND programming" --top 5
        """),
    )
    parser.add_argument("--query", "-q", type=str, default=None,
                        help="Run a single query and exit (non-interactive)")
    parser.add_argument("--top", "-n", type=int, default=10,
                        help="Number of results to show (default: 10)")
    parser.add_argument("--index", type=str, default=DEFAULT_INDEX_PATH,
                        help="Path to the index file (default: index.json)")
    args = parser.parse_args()

    # Load the engine
    try:
        engine = SearchEngine(index_path=args.index)
    except FileNotFoundError as exc:
        print(_c(RED, f"\n[ERROR] {exc}\n"))
        sys.exit(1)

    if args.query:
        # Non-interactive single-query mode
        results = engine.search(args.query, top_n=args.top)
        print_results(results, args.query)
        if len(results) < 3:
            suggestions = engine.did_you_mean(args.query)
            print_suggestions(suggestions)
    else:
        interactive_loop(engine, top_n=args.top)


if __name__ == "__main__":
    main()
