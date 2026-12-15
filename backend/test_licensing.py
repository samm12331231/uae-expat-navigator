import json
from backend.guides import guide,ROOT
from backend.licensing import RULES,NAMES,norm
from backend.official import official_url
import pytest

def test_every_origin():
    assert len(RULES)==60
    for country in RULES:
        r=guide('convert my '+country+' license to dubai license')
        assert 'direct exchange list' in r['answer'],country
    for name in json.loads((ROOT/'countries.json').read_text()).values():
        if name=='United Arab Emirates':continue
        r=guide('convert my '+name+' license to dubai license')
        expected=NAMES[norm(name)]
        if expected in RULES:
            assert 'direct exchange list' in r['answer'],name
        else:
            assert all(k in r['answer'] for k in ('can’t directly','Golden Chance','1,992','school','theory','road test')),name
            assert len(r['source_documents'])==3

def test_conversation():
    prev=''
    for q,expected in [('i want to convert my pakistan license to dubai license am i eligible','Pakistan'),
                       ('pakistan license','Pakistan'),('pakistan','Pakistan'),('how much','1,992'),
                       ('what if i fail','practical training'),('what about India','India'),
                       ('what about a UK licence','Britain'),('how long is a mission work permit valid','three months')]:
        r=guide(f'Previous topic: {prev}\nCurrent question: {q}')
        assert r and expected in r['answer'],q
        prev=r['topic']

@pytest.mark.parametrize('q,key',[
 ('i am Pakistani with a British licence','Britain'),
 ('Indian passport with a Canadian licence','nationality'),
 ('can i convery my indian license to dubai license','1,992'),
 ('Pakistani driving license','1,992'),('Canadian G2 license','excluded'),
 ('Texas drivers license','US nationality'),('Golden visa','ICP'),
 ('how long is a temporary work permit valid','six months'),
 ('can a student work on a training permit','three months'),
 ('how many years is a renewed Dubai driving licence valid','five years')])
def test_examples(q,key):assert key in guide(q)['answer']

def test_domains():
    assert official_url('https://www.rta.ae/path')
    assert not official_url('https://rta.ae.invalid/path')
