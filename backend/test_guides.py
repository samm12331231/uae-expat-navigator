import pytest
from backend.guides import guide
from backend.search import search
import re

@pytest.mark.parametrize("question,expected",[
 ("i want to convert. my indian license to dubai license","can’t directly"),
 ("how to exchange my Indian driving licence","Golden Chance"),
 ("convert licence from India","traffic file"),
 ("Previous topic: driving india\nCurrent question: how much?","1,992"),
 ("Previous topic: driving india\nCurrent question: what if I fail?","practical training"),
 ("Previous topic: driving india\nCurrent question: do I need theory classes?","Knowledge training"),
 ("Previous topic: driving india\nCurrent question: what documents?","Emirates ID"),
 ("Previous topic: driving india\nCurrent question: what documents for student visa?","health insurance"),
 ("Indian passport with a UK licence","Britain"),
 ("expired Indian licence","still valid"),
 ("Who sponsors a student visa?","institution"),
 ("how long is a Golden Visa holder’s work permit valid?","two-year"),
 ("How long is a mission work permit valid?","three months"),
 ("how long is an overseas work permit valid?","two years"),
 ("what documents for remote work visa?","3,500"),
 ("what papers for status change?","both passport"),
 ("How long does status adjustment take?","48 hours"),
 ("What documents to sponsor my wife?","passport"),
 ("Does a property owner need a sponsor?","guarantor"),
 ("how long is private sector residence valid?","two years"),
 ("how to renew work residence permit?","ICP Smart Services")])
def test_guides(question,expected):
    r=guide(question)
    assert r and expected in r['answer']
    assert set(map(int,re.findall(r'\[(\d+)\]',r['answer'])))==set(range(1,len(r['source_documents'])+1))

@pytest.mark.parametrize('q,expected',[
 ('student sponsor','permit_student'),('mission work permit duration','permit_mission'),
 ('remote work salary requirement','virtual_work'),('change visa status','status_change'),
 ('work residence renewal','residency_work'),('real estate owner','permit_owner'),
 ('family visa requirements','permit_family'),('overseas work permit documents','permit_overseas'),
 ('golden visa work permit','permit_golden'),('private sector residence duration','private_sector')])
def test_rank(q,expected):
    assert expected in search(q)[0]['source']
