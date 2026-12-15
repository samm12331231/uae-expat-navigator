"""Regenerate the browser search index using pip install pypdf."""
from pathlib import Path
import hashlib, json, re, unicodedata
from pypdf import PdfReader
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.security import quarantine

ROOT = Path(__file__).resolve().parents[1]
def extract(pdf):
    pages = []
    for page in PdfReader(pdf).pages:
        text = unicodedata.normalize("NFKC", page.extract_text())
        text = re.sub(r'[\ue000-\uf8ff]', ' ', text)
        text = ' '.join(text.split())
        text = re.split(r'Search\.\.|\d+/\d+/\d+, \d+:\d+ [AP]M|0022480da975',text)[0]
        pages.append(quarantine(text).replace("Collapse AllService Details","").replace("Start service","").strip())
    return pages

if __name__ == '__main__':
    approved=json.loads((ROOT/'data/reviewed.json').read_text())
    actual={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'data/pdfs').glob('*.pdf')}
    if approved!=actual:
        raise ValueError("Review PDF changes before updating data/reviewed.json")
    docs = {p.stem:extract(p) for p in sorted((ROOT/'data/pdfs').glob('*.pdf'))}
    if not docs or not all(any(v) for v in docs.values()):
        raise ValueError("Missing PDF text")
    (ROOT/'data/pages.json').write_text(json.dumps(docs, ensure_ascii=False, indent=2))
