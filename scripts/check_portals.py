"""Compare public service text against the last reviewed hashes."""
import hashlib,json,re,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.actions import PORTALS

def fingerprint(item):
    key,(_,url,_)=item
    try:
        with urlopen(url,timeout=12) as r:
            body=r.read(5000000)
            if r.headers.get_content_type()=='text/html':
                html=re.sub(r'<(script|style).*?</\1>', '',body.decode(errors='ignore'),flags=re.I|re.S)
                body=' '.join(re.sub('<[^>]*>',' ',html).split()).encode()
            if len(body)<150 or urlsplit(r.url).hostname!=urlsplit(url).hostname:
                return key,'REVIEW'
            return key,hashlib.sha256(body).hexdigest()
    except OSError as e:
        return key,'UNAVAILABLE '+str(getattr(e,'code',''))

if __name__=='__main__':
    path=Path('data/portal-hashes.json')
    with ThreadPoolExecutor(4) as pool:
        current=dict(pool.map(fingerprint,PORTALS.items()))
    if '--baseline' in sys.argv:path.write_text(json.dumps(current,indent=2)+'\n')
    baseline=json.loads(path.read_text())
    flagged=[k for k,v in current.items() if v!=baseline.get(k) or len(v)!=64]
    print('Review:',flagged)
    sys.exit(bool(flagged))
