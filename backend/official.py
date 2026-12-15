"""Read-only, domain-restricted official lookups for gaps in saved evidence."""
import json, os, re
from urllib.parse import urlsplit
from urllib.request import Request
from dotenv import dotenv_values
from backend.security import LOG,RULES,provider_open,reserve,sensitive
from backend.voice import CONFIG
DOMAINS=('rta.ae','icp.gov.ae','gdrfad.gov.ae','mohre.gov.ae','u.ae','dubai.ae','moi.gov.ae','tamm.abudhabi','abudhabimobility.gov.ae')
ADVICE="""You are a practical UAE public services guide. Resolve short follow-ups against the last relevant topic.
Answer the actual question first. Distinguish the licence issuer from passport nationality,
residents from visitors, Dubai from other emirates, and Golden Residence from a work permit
for someone who already holds it. Never ask again for a detail the person supplied.
Explain eligibility and exceptions, give numbered next steps in order, name the authority,
and distinguish government fees from optional costs. For an ineligible route, explain
the verified alternative. Ask at most one targeted clarification if it changes the result.
Use plain language in the user's language. No generic preambles. Never infer personal facts
or invent a rule. Do not conflate similar services. Prefer the current issuing authority.
"""
def official_url(url):
    p=urlsplit(url)
    return p.scheme=='https' and not p.username and any(p.hostname==d or (p.hostname or '').endswith('.'+d) for d in DOMAINS)

def parse(data):
    refs=[]
    parts=[]
    for m in data.get('output',[]):
        if m.get('type')!='message':continue
        for block in m.get('content',[]):
            if block.get('type')!='output_text':continue
            text=block['text']
            edits=[]
            for a in block.get('annotations',[]):
                if a.get('type')!='url_citation':continue
                url=a['url']
                if not official_url(url):return
                if url not in [x['url'] for x in refs]:
                    refs.append(dict(url=url,source=a.get('title') or urlsplit(url).hostname,excerpt='Official service page consulted for this answer.'))
                edits.append((a['start_index'],a['end_index'],[x['url'] for x in refs].index(url)+1))
            for start,end,i in sorted(edits,reverse=True):
                text=text[:start]+f' [{i}]'+text[end:]
            parts.append(text.replace('**','').strip())
    answer='\n'.join(parts)
    if refs and answer and 'http' not in answer and not sensitive(answer):
        return dict(answer=answer,source_documents=refs,tool_calls={},topic='official')

def lookup(question):
    key=os.getenv('OPENAI_API_KEY') or dotenv_values(CONFIG,interpolate=False).get('OPENAI_API_KEY')
    if not key or sensitive(question) or not reserve('openai'):return
    body=dict(model=os.getenv('NAVIGATOR_SEARCH_MODEL','gpt-5.4-mini'),store=False,max_output_tokens=1500,reasoning={'effort':'low'},
              instructions=RULES+ADVICE+"""Use official UAE web search evidence only. Cite supporting pages inline using web citations. Keep under 180 words. No markdown links or headings. Never put private identifiers into search queries.""",
              input=question,tools=[dict(type='web_search',filters=dict(allowed_domains=list(DOMAINS)))],
              tool_choice='required',max_tool_calls=1)
    request=Request('https://api.openai.com/v1/responses',data=json.dumps(body).encode(),
                    headers={'Authorization':'Bearer '+key.strip(),'Content-Type':'application/json'})
    try:
        with provider_open(request,timeout=22) as r:return parse(json.load(r))
    except (OSError,ValueError,KeyError,TypeError,IndexError):
        LOG.warning('navigator official lookup unavailable')
