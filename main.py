#!/usr/bin/env python3
"""
main.py  —  wikisearch CLI
==========================
Interactive command-line search engine over Wikipedia articles.

Usage
-----
    python main.py                        # interactive REPL
    python main.py -q "machine learning"  # single query, then exit
    python main.py -q "python" -n 5       # top 5 results

Query syntax
------------
    calculus                              plain multi-word
    "quantum mechanics"                   exact phrase
    python AND programming                boolean AND
    python OR java                        boolean OR
    evolution NOT darwin                  boolean NOT
"""

import argparse
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from colorama import Fore, Style, init as colorama_init

from wikisearch.engine  import SearchEngine
from wikisearch.indexer import INDEX_FILE

colorama_init(autoreset=True)

# ── colour helpers ────────────────────────────────────────────────────────────

def _b(s):  return Style.BRIGHT + str(s) + Style.RESET_ALL
def _c(colour, s): return colour + str(s) + Style.RESET_ALL


# ── display ───────────────────────────────────────────────────────────────────

BANNER = r"""
 __      __ _  _      _  ____                          _
 \ \    / /(_)| |    (_)|  _ \  ___   __ _  _ __  ___ | |__
  \ \  / / | || |/ /  | | |_) |/ _ \ / _` || '__|/ __|| '_ \
   \ \/ /  | ||   <   | |  _ <|  __/| (_| || |  | (__ | | | |
    \__/   |_||_|\_\ _|_|_| \_\\___| \__,_||_|   \___||_| |_|
    Wikipedia Search Engine                           v1.0
"""


def show_banner(num_docs: int, vocab: int) -> None:
    print(_c(Fore.CYAN, BANNER))
    print(f"  Corpus: {_b(num_docs)} articles  |  "
          f"Vocabulary: {_b(f'{vocab:,}')} tokens\n")
    print(_c(Fore.WHITE,
          '  Type a query and press Enter.  '
          'Type "help" for syntax.  "quit" to exit.\n'))


def show_help() -> None:
    print(_c(Fore.YELLOW, textwrap.dedent("""
  ┌─ Query Syntax ──────────────────────────────────────────────┐
  │  plain          calculus                                     │
  │  phrase         "quantum mechanics"                          │
  │  AND            python AND programming                       │
  │  OR             python OR java                               │
  │  NOT            evolution NOT darwin                         │
  │  mixed          "deep learning" AND python NOT java          │
  ├─ Commands ──────────────────────────────────────────────────┤
  │  help           show this message                            │
  │  quit / exit    leave the program                            │
  └─────────────────────────────────────────────────────────────┘
""")))


def show_results(results, query: str) -> None:
    if not results:
        print(_c(Fore.YELLOW, f'\n  No results found for "{query}".\n'))
        return

    print(_c(Fore.GREEN,
          f'\n  {len(results)} result(s) for: ')
          + _b(f'"{query}"'))
    print("  " + "─" * 62)

    for r in results:
        bar_len = min(int(r.score / 2), 25)
        bar     = "▓" * bar_len
        print()
        print(f"  {_b(r.rank)}.  {_c(Fore.CYAN, r.title)}")
        print(f"      score : {_c(Fore.GREEN, f'{r.score:.4f}')}  "
              f"{_c(Fore.WHITE, bar)}")
        if r.url:
            print(f"      url   : {_c(Fore.WHITE, r.url)}")
        snippet = r.summary[:220].replace("\n", " ")
        wrapped = textwrap.fill(snippet, width=68,
                                initial_indent="      ",
                                subsequent_indent="      ")
        print(_c(Fore.WHITE, wrapped))

    print()


def show_suggestions(suggestions: dict) -> None:
    for bad, good in suggestions.items():
        if good:
            print(_c(Fore.YELLOW,
                  f'  Did you mean "{good}" instead of "{bad}"?'))


# ── interactive REPL ──────────────────────────────────────────────────────────

def repl(engine: SearchEngine, top_n: int) -> None:
    show_banner(engine.num_docs, engine.vocab_size)

    while True:
        try:
            raw = input(_c(Fore.CYAN, "  Search ❯ ")).strip()
        except (EOFError, KeyboardInterrupt):
            print(_c(Fore.WHITE, "\n  Goodbye!\n"))
            break

        if not raw:
            continue
        if raw.lower() in ("quit", "exit", "q"):
            print(_c(Fore.WHITE, "  Goodbye!\n"))
            break
        if raw.lower() == "help":
            show_help()
            continue

        results = engine.search(raw, top_n=top_n)
        show_results(results, raw)

        if len(results) < 3:
            show_suggestions(engine.did_you_mean(raw))


# ── entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(
        prog="main.py",
        description="wikisearch — Intelligent Wikipedia Search Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              python main.py
              python main.py -q "machine learning"
              python main.py -q "python AND programming" -n 5
        """),
    )
    ap.add_argument("-q", "--query", metavar="QUERY",
                    help="run one query and exit")
    ap.add_argument("-n", "--top", type=int, default=10, metavar="N",
                    help="number of results to show (default: 10)")
    ap.add_argument("--index", default=INDEX_FILE, metavar="FILE",
                    help="path to index.json")
    args = ap.parse_args()

    try:
        engine = SearchEngine(index_file=args.index)
    except FileNotFoundError as exc:
        print(_c(Fore.RED, f"\n[ERROR] {exc}\n"))
        sys.exit(1)

    if args.query:
        results = engine.search(args.query, top_n=args.top)
        show_results(results, args.query)
        if len(results) < 3:
            show_suggestions(engine.did_you_mean(args.query))
    else:
        repl(engine, top_n=args.top)


if __name__ == "__main__":
    main()
