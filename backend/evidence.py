"""Evidence selection that can be evaluated without API credentials."""

NO_EVIDENCE = "I don't have official information on that."


def select_passages(documents, limit=6, per_source=2):
    """Keep retrieval order and retain corroborating chunks from each source."""
    passages = []
    seen = set()
    counts = {}
    for doc in documents:
        source = doc.metadata.get("source")
        content = doc.page_content.strip()
        key = (source, content)
        if not source or not content or key in seen or counts.get(source, 0) >= per_source:
            continue
        seen.add(key)
        counts[source] = counts.get(source, 0) + 1
        passages.append(doc)
        if len(passages) >= limit:
            break
    return passages


def source_references(documents):
    """List each consulted document once, in retrieval order."""
    return [{"source": name} for name in dict.fromkeys(doc.metadata["source"] for doc in documents)]
