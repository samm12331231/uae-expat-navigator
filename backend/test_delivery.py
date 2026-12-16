import json
from fastapi.testclient import TestClient
from backend.main import app
from backend.actions import procedure,gratuity,destinations
from backend.security import reserve
from backend.benchmark import cases

def test_free(monkeypatch,tmp_path):
    monkeypatch.setenv('NAVIGATOR_FREE','1')
    assert not any(reserve(k,root=tmp_path) for k in ['openai','voice'])
    with TestClient(app) as client:
        for question in ['check Dubai visa validity','exchange my Pakistani driving licence in Dubai']:
            resp=client.post('/ask/stream',json=dict(question=question))
            assert resp.text.endswith('data: [DONE]\n\n')
            frames=[json.loads(x[6:]) for x in resp.text.split('\n\n')[:-2]]
            result=next(x['data'] for x in frames if x['type']=='data-result')
            assert result['answer']==''.join(x['delta'] for x in frames if x['type']=='text-delta')
            assert result['sources'] and result['actions'][0]['url'].startswith('https://')
        assert client.post('/feedback?event=arbitrary').status_code==422

def test_routes():
    assert procedure('Sharjah','service valid')['topic']=='service valid'
    assert procedure('Dubai','service track')['topic']=='service dubai'
    assert not destinations('work permit for golden visa','',{})
    assert 'falls below' in procedure('golden visa property AED 1.9 million','')['answer']
    assert 'meets' in procedure('golden visa salary AED 30k','')['answer']
    assert gratuity(3000,6)==13500
    assert len(set(cases(0))|set(cases(1)))==200
