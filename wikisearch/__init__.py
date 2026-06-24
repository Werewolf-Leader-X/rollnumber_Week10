"""
wikisearch — Intelligent Wikipedia Search Engine
=================================================
Modules
-------
fetcher   : downloads Wikipedia articles and stores them as JSON
indexer   : builds and saves a persistent inverted index to disk
scorer    : ranks documents by TF-IDF relevance score
parser    : tokenises and normalises query strings
engine    : high-level SearchEngine class used by the CLI
"""

__version__ = "1.0.0"
