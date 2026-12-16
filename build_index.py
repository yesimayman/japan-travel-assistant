"""Step 2 - Chunking + embeddings + vector database.

Reads the articles in data/, splits them into small chunks (keeping track of
which city and which guide section - "See", "Do", "Eat"... - each chunk comes
from), and stores them in a local ChromaDB vector database.

ChromaDB turns every chunk into an embedding (a vector of numbers that captures
its meaning) with a small built-in model, so similar texts end up close together.

Run:  python build_index.py
"""

from __future__ import annotations

import glob
import json
import re

import chromadb

import config

# Wikivoyage plain text marks sections like "== See ==" or "=== Temples ==="
HEADING = re.compile(r"^(=+)\s*(.+?)\s*\1\s*$")


def split_into_sections(text: str) -> list[tuple[str, str]]:
    """Split an article into (section_name, section_text) pairs."""
    sections = []
    current_name, current_lines = "Introduction", []

    for line in text.splitlines():
        match = HEADING.match(line.strip())
        if match:
            if current_lines:
                sections.append((current_name, "\n".join(current_lines)))
            current_name, current_lines = match.group(2), []
        elif line.strip():
            current_lines.append(line.strip())

    if current_lines:
        sections.append((current_name, "\n".join(current_lines)))
    return sections


def chunk_text(text: str, size: int) -> list[str]:
    """Group paragraphs into chunks of roughly `size` characters."""
    chunks, current = [], ""
    for paragraph in text.split("\n"):
        if current and len(current) + len(paragraph) > size:
            chunks.append(current.strip())
            current = ""
        current += paragraph + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def build_documents(article: dict) -> list[tuple[str, str, dict]]:
    """Turn one article into (id, text, metadata) triples ready for ChromaDB."""
    city = article["city"]
    documents = []
    for section, section_text in split_into_sections(article["text"]):
        for i, chunk in enumerate(chunk_text(section_text, config.CHUNK_SIZE)):
            doc_id = f"{city}|{section}|{i}"
            # Prefix the city and section so the embedding "knows" the context
            text = f"{city} - {section}\n{chunk}"
            documents.append((doc_id, text, {"city": city, "section": section}))
    return documents


def main() -> None:
    files = sorted(glob.glob(f"{config.DATA_DIR}/*.json"))
    if not files:
        print("No data found. Run: python fetch_data.py")
        return

    client = chromadb.PersistentClient(path=config.DB_DIR)
    # Start fresh each time so re-running does not create duplicates
    if config.COLLECTION_NAME in [c.name for c in client.list_collections()]:
        client.delete_collection(config.COLLECTION_NAME)
    collection = client.create_collection(config.COLLECTION_NAME)

    total = 0
    for path in files:
        with open(path, encoding="utf-8") as f:
            article = json.load(f)
        docs = build_documents(article)
        if not docs:
            continue
        ids, texts, metadatas = zip(*docs)
        # Duplicate section names inside one article would clash: make ids unique
        ids = [f"{doc_id}|{n}" for n, doc_id in enumerate(ids)]
        collection.add(ids=list(ids), documents=list(texts), metadatas=list(metadatas))
        total += len(docs)
        print(f"  indexed {article['city']}: {len(docs)} chunks")

    print(f"Done: {total} chunks stored in '{config.DB_DIR}/'.")
    print("Next step: python assistant.py")


if __name__ == "__main__":
    main()
