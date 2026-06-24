# wikisearch — Intelligent Wikipedia Search Engine

A command-line search engine that scrapes, indexes, and ranks Wikipedia
articles.  Built as the Week 11–12 Capstone project.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        main.py  (CLI)                            │
│   user types a query → results printed in ranked order           │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│              wikisearch.engine  (SearchEngine)                   │
│                                                                  │
│  ┌─────────────────┐   ┌──────────────────┐                     │
│  │  parser.py      │   │  scorer.py        │                     │
│  │  ─────────────  │   │  ──────────────── │                     │
│  │  parse()        │──▶│  score_documents()│                     │
│  │  did_you_mean() │   │  score_phrase()   │                     │
│  │  suggest_terms()│   └────────┬──────────┘                     │
│  └─────────────────┘            │                                │
│                                 ▼                                │
│                   ┌─────────────────────────┐                   │
│                   │  indexer.py             │                   │
│                   │  ─────────────────────  │                   │
│                   │  load()  ←  index.json  │  (disk, one-time) │
│                   │  idf()                  │                   │
│                   └─────────────────────────┘                   │
└──────────────────────────────────────────────────────────────────┘

One-time setup pipeline:
  fetcher.py  ──▶  corpus/*.json  ──▶  build_index.py  ──▶  index.json
```

---

## Repository Structure

```
your-repo/
├── corpus/               ← 62 Wikipedia article JSON files
├── wikisearch/           ← Modular Python package
│   ├── __init__.py
│   ├── fetcher.py        ← Wikipedia article downloader
│   ├── indexer.py        ← Inverted index builder & loader
│   ├── scorer.py         ← TF-IDF ranking
│   ├── parser.py         ← Query parsing (boolean, phrase, fuzzy)
│   └── engine.py         ← SearchEngine facade
├── main.py               ← CLI entry point
├── build_index.py        ← Index builder (run once)
├── index.json            ← Pre-built persistent index
├── requirements.txt
└── README.md
```

---

## Setup (from a clean clone)

### 1 — Clone & enter

```bash
git clone https://github.com/<user>/<repo>.git
cd <repo>
```

### 2 — Virtual environment

```bash
python3 -m venv venv
source venv/bin/activate      # Linux / macOS
# venv\Scripts\activate       # Windows
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Build the index  *(corpus is already committed; just run this)*

```bash
python build_index.py
```

---

## Usage

### Interactive mode

```bash
python main.py
```

```
  Search ❯ machine learning
  Search ❯ "natural language processing"
  Search ❯ python AND programming
  Search ❯ python OR java
  Search ❯ evolution NOT darwin
  Search ❯ help
  Search ❯ quit
```

### Single-query mode

```bash
python main.py -q "machine learning"
python main.py -q "python AND programming" -n 5
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `-q` / `--query` | — | One query then exit |
| `-n` / `--top`   | 10 | Number of results |
| `--index`        | `index.json` | Custom index path |

---

## Query Syntax

| Syntax | Example |
|--------|---------|
| Multi-word | `machine learning` |
| Phrase | `"quantum mechanics"` |
| AND | `python AND programming` |
| OR  | `python OR java` |
| NOT | `evolution NOT darwin` |
| Mixed | `"deep learning" AND python NOT java` |

Queries are **case-insensitive**.

---

## Features

| Feature | Status |
|---------|--------|
| 60+ article corpus (JSON files) | ✅ |
| Persistent inverted index | ✅ |
| TF-IDF ranking | ✅ (bonus) |
| Phrase queries | ✅ (bonus) |
| Boolean AND / OR / NOT | ✅ (bonus) |
| Fuzzy "Did you mean?" | ✅ (bonus) |
| Autocomplete API | ✅ (bonus) |
| Architecture diagram | ✅ (bonus) |

---

## Design Decisions

**Why TF-IDF instead of raw TF?**
Raw term frequency gives unfair advantages to long documents.
Multiplying by IDF down-weights tokens that appear in most documents
(e.g., "the", "is") and up-weights distinctive terms, producing
more relevant rankings.

**Why store token positions?**
Positions are needed for exact phrase matching without re-reading
disk files at query time.  The index is larger but all lookups stay O(1).

**Why no stop-word removal?**
Removing stop words would silently break phrase queries like
"theory of relativity".  BM25/TF-IDF's IDF factor already penalises
high-frequency words naturally.
