"""Persistent hybrid search. Rebuild with python -m backend.search."""
import json, os, re, functools
from pathlib import Path
from urllib.request import Request,urlopen
import apsw, sqlite_vec
from backend.security import quarantine

ROOT=Path(__file__).resolve().parents[1]/'data'
DB=ROOT/'navigator.sqlite'
MODEL='all-minilm'
LABELS={
 'residency':'retiree retirement',
 'educational':'school university student education',
 'general':'family of foreign resident spouse children',
 'uae_national':'family of UAE or GCC citizen',
 'work':'employment free zone private government',
 'property':'real estate owner'}
def label(name):
    if 'renewal' in name:
        return 'ICP residence visa renewal '+LABELS[name.split('residency_')[-1] if 'residency_' in name else 'residency']
    return name.replace('ICP_visa_status_change','GDRFA change visa status adjustment').replace('_',' ')

def connect(path):
    db=apsw.Connection(str(path))
    db.enable_load_extension(True)
    db.load_extension(sqlite_vec.loadable_path())
    db.enable_load_extension(False)
    return db

def embed(texts):
    port=int(os.getenv('OLLAMA_PORT','11434'))
    req=Request(f'http://127.0.0.1:{port}/api/embed',data=json.dumps(dict(model=MODEL,input=texts,keep_alive='1h')).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=30) as r:
        return [sqlite_vec.serialize_float32(v) for v in json.load(r)['embeddings']]

def chunks(name,pages):
    for page,text in enumerate(pages,1):
        text=quarantine(text)
        if not text:continue
        if ('renewal' in name and page<3) or ('MOHRE' in name and page==7) or (name=='RTA_service_details' and page not in (2,3,4,5)):
            continue
        if name.endswith('_family') and page==2:
            text=text.split('Terms And Conditions')[0]
        if 'renewal' in name and page==4:
            text=text[text.find('Passport valid'):]
        text=re.split(r'Service details last updated|Did you find this content|Copyright ©|Customer pulse|www.mohre.gov.ae',text)[0]
        words=text.split()
        for i in range(0,len(words),65):
            piece=' '.join(words[i:i+85])
            if len(piece)>65:
                yield (name,page,piece)
            if i+85>=len(words):break

def build():
    pages=json.loads((ROOT/'pages.json').read_text())
    tmp=DB.with_suffix('.sqlite.tmp')
    tmp.unlink(missing_ok=True)
    db=connect(tmp)
    db.execute("create virtual table docs using fts5(title,name unindexed,page unindexed,body,tokenize='porter unicode61')")
    db.execute('create virtual table vectors using vec0(embedding float[384])')
    rows=list(dict.fromkeys(row for name,p in pages.items() for row in chunks(name,p)))
    inputs=[label(n)+' | '+text for n,p,text in rows]
    with db:
        for i in range(0,len(rows),16):
            vectors=embed(inputs[i:i+16])
            for (name,page,body),vec in zip(rows[i:i+16],vectors,strict=True):
                db.execute('insert into docs values(?,?,?,?)',(label(name),name,page,body))
                db.execute('insert into vectors(rowid,embedding) values(?,?)',(db.last_insert_rowid(),vec))
    db.close()
    tmp.replace(DB)
    audit=['# PDF coverage','','Document | Pages | Indexed passages | Scope','---|---:|---:|---']
    for name,p in pages.items():
        scope='Exchange example only, excluded from general answers' if name.startswith('RTA_driving') else label(name)
        audit.append(f'{name} | {len(p)} | {sum(n==name for n,_,_ in rows)} | {scope}')
    (ROOT/'coverage.md').write_text('\n'.join(audit)+'\n')
    print(len(rows),sum(map(len,pages.values())),len(set(r[0] for r in rows)))

@functools.lru_cache(128)
def search(q):
    from backend.local_agent import terms
    keys=terms(q)-{'who','when','where','why','long','much','will','there','valid','want'}
    if not keys:return []
    db=connect(DB)
    ranks={}
    pattern=' OR '.join('"'+k+'"' for k in sorted(keys))
    lex=[r[0] for r in db.execute("select rowid from docs where docs match ? order by bm25(docs,3,0,0,1) limit 30",(pattern,))]
    try:
        dense=list(db.execute('select rowid,distance from vectors where embedding match ? and k=30 order by distance',(embed([q])[0],)))
    except (OSError,ValueError):
        dense=[]
    if not lex and (not dense or dense[0][1]>1.02):return []
    for ids in (lex,[i for i,d in dense if d<1.24]):
        for j,i in enumerate(ids):ranks[i]=ranks.get(i,0)+1/(12+j)
    for i in ranks:
        title,name,body=db.execute("select title,name,body from docs where rowid=?",(i,)).fetchone()
        if ('renewal' in keys) != ('renewal' in name):
            ranks[i]*=0.35
        ranks[i]*=1+0.26*len(keys & terms(title))
        if 'requirements' in keys and re.search('Required Documents|Requirements [1.]',body):
            ranks[i]*=1.65
        if 'fees' in keys and 'Fees' in body:ranks[i]*=1.5
    result=[]
    seen=set()
    for i in sorted(ranks,key=ranks.get,reverse=True):
        n,p,b=db.execute('select name,page,body from docs where rowid=?',(i,)).fetchone()
        if n.startswith('RTA_driving') or b in seen:continue
        seen.add(b)
        result.append(dict(source=n+'.pdf',page=p,excerpt=b))
        if len(result)==6:break
    db.close()
    return result

if __name__=='__main__':build()
