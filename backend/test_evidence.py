from types import SimpleNamespace

from backend.evidence import select_passages, source_references


def passage(source, content):
    return SimpleNamespace(metadata={"source": source}, page_content=content)


def test_keeps_distinct_passages_and_removes_duplicates():
    first = passage("RTA.pdf", "Required documents")
    second = passage("RTA.pdf", "Eligibility conditions")
    other = passage("ICP.pdf", "Visa status")
    evidence = select_passages([
        first, passage("RTA.pdf", "Required documents "), second,
        passage("RTA.pdf", "Third chunk"), passage(None, "No source"), other,
    ])
    assert evidence == [first, second, other]
    assert source_references(evidence) == [{"source": "RTA.pdf"}, {"source": "ICP.pdf"}]


def test_empty_evidence_has_no_sources():
    assert select_passages([passage("RTA.pdf", " ")]) == []
    assert source_references([]) == []
