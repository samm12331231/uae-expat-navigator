from backend.local_agent import grounded, NO_EVIDENCE
from backend.config import source_authority

def test_selection():
    docs = [dict(source='a.pdf'), dict(source='b.pdf')]
    for invalid in (2,-1,None,True,3):
        assert grounded({'source':invalid,'answer':'x'},docs)['answer']==NO_EVIDENCE
    assert grounded({'source':1,'answer':'Text'},docs)['source_documents']==[docs[1]]

def test_retrieve():
    from backend.search import search
    assert any(d["source"].endswith("student.pdf") for d in search("student residence"))
    assert not search("chocolate brownies")

def test_agencies():
    assert 'Dubai' not in source_authority('GDRFA_renewal_residency.pdf')
    assert source_authority('GDRFA_renewal_residency.pdf').startswith('Federal')
    assert source_authority('ICP_visa_status_change.pdf').startswith('General')

def test_agent_no_evidence():
    from backend.local_agent import get_agent
    assert get_agent()("chocolate brownies")["answer"] == NO_EVIDENCE

def test_exact_quote_corrects_misattributed_reference():
    quote = "The educational institution serves as the student's host and guarantor."
    docs = [{"excerpt":"Other service"}, {"excerpt":"Student residence. "+quote}]
    result = grounded({"answer":quote,"source":0}, docs)
    assert result["source_documents"] == [docs[1]]
