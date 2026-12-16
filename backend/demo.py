"""Single-worker invite-link demo behind a loopback Cloudflare Tunnel."""
import hmac
import os
import re
import time
from collections import deque
from fastapi import FastAPI, Request, Response
from starlette.middleware.cors import CORSMiddleware
from backend.main import app as navigator
from backend.security import LOG

token=os.getenv("NAVIGATOR_DEMO_PATH","")
public=not token and os.getenv("NAVIGATOR_FREE")=="1"
if (not public and not re.fullmatch(r'[A-Za-z0-9_-]{22,}',token)) or os.getenv('NAVIGATOR_MODE','local')!='local':
    raise RuntimeError('Use a private random invite and local retrieval.')
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=navigator.router.lifespan_context)
static_origin="https://navigator-uae.onrender.com"
calls={'ask':deque(),'speech':deque(),'feedback':deque()}
busy=set()

def allowed(kind,client,now):
    queue=calls[kind]
    while queue and now-queue[0][0]>=3600:
        queue.popleft()
    if len(queue)>=60 or sum(now-t<60 for t,_ in queue)>=12:
        return False
    if sum(who==client for _,who in queue)>=30 or sum(who==client and now-t<60 for t,who in queue)>=6:
        return False
    queue.append((now,client))
    return True

@app.middleware("http")
async def limits(request: Request, call_next):
    invite,sep,route=request.url.path[1:].partition('/')
    if public:
        route=request.url.path[1:]
    elif not sep or not hmac.compare_digest(invite.encode(),token.encode()):
        return Response(status_code=404)
    kind=route.split('/')[0]
    if route not in {"","index.html","style.css","app.js","voice.js","creek.svg","health","ask","ask/stream","feedback"} and not re.fullmatch(r'documents/[a-zA-Z0-9_]+\.pdf|speech/[a-zA-Z0-9_-]{32}',route):
        return Response(status_code=404)
    if kind in calls:
        if request.method!='POST':
            return Response(status_code=405)
        if request.headers.get('sec-fetch-site') in ('cross-site','same-site') and not (public and request.headers.get('origin')==static_origin):
            return Response(status_code=403)
        size=request.headers.get('content-length','')
        if not re.fullmatch('[0-9]{1,4}',size) or int(size)>5000:
            return Response(status_code=413)
        client=request.client.host if public else request.headers.get('cf-connecting-ip') or request.client.host
        if kind in busy or not allowed(kind,client,time.monotonic()):
            LOG.warning("navigator block=rate")
            return Response(status_code=429,headers={'Retry-After':'60'})
        busy.add(kind)
    try:
        response=await call_next(request)
        response.headers.update({
            'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
            'X-Content-Type-Options':'nosniff','Cache-Control':'no-store',
            'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; media-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        })
        return response
    finally:
        busy.discard(kind)

if public:
    app.add_middleware(CORSMiddleware,allow_origins=[static_origin],
                       allow_methods=["GET","POST"],allow_headers=["Content-Type"])
app.mount("/"+token,navigator)
