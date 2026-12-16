import asyncio
import re
import unicodedata
import hashlib,json
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from backend.events import stream,count
from backend.actions import procedure,destinations,PORTALS
from typing import Literal
from backend.security import LOG, REFUSAL, sensitive, safe_result
import os
from fastapi import FastAPI, HTTPException
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager

from backend.licensing import ORIGINS
from backend.voice import remember, playback
from dotenv import load_dotenv

load_dotenv()


@asynccontextmanager
async def lifespan(server: FastAPI):
    if os.getenv("NAVIGATOR_MODE", "local") == "local":
        from backend.local_agent import get_agent
    else:
        from backend.agent import get_agent
    app.state.agent = get_agent()
    yield


app = FastAPI(title="UAE Expat Navigator", lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.exception_handler(RequestValidationError)
async def invalid_request(request,exc):
    return JSONResponse({"detail":"Invalid request."},status_code=422)

REVIEWED=json.loads((Path(__file__).resolve().parents[1]/'data/reviewed.json').read_text())
TOPICS={"service "+k for k in PORTALS}|{'driving '+name.lower() for name in ORIGINS}|{'official'}|{name[:-4] for name in REVIEWED}|{'driving india','driving golden chance','driving exchange'}
DENIED=dict(answer=REFUSAL,sources=[],tool_calls={},audio_id="",topic="")

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


@app.get("/documents/{name}")
def document(name: str):
    root = FRONTEND.parent / "data" / "pdfs"
    if name not in REVIEWED or (root/name).is_symlink() or not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=REVIEWED[name]:
        raise HTTPException(404)
    return FileResponse(root / name, media_type="application/pdf")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=380, pattern=r"\S")
    history: list[str] = Field(default_factory=list,max_length=3)
    previous: str = Field(default="", max_length=380)


class AskResponse(BaseModel):
    answer: str
    sources: list
    tool_calls: dict
    audio_id: str
    topic: str = ""
    actions: list = Field(default_factory=list)
    device_voice: bool = False


def unrelated(text):
    text=unicodedata.normalize("NFKC",text).casefold()
    return bool(re.search(r"\b(?:python|javascript|sql|pandas|excel|programming|coding)\b.{0,120}\b(?:duplicates?|rows?|arrays?|code|function|script|loops?)\b|\b(?:find|remove|identify|detect|count)\b.{0,35}\bduplicates?\b.{0,35}\b(?:rows?|columns?|list|array|spreadsheet|dataframe)\b|\b(?:write|generate|debug|explain) (?:me )?(?:a |some )?(?:python|javascript|sql|code|poem|recipe)\b",text,re.S))

@app.post("/ask", response_model=AskResponse)
async def ask(req: AskRequest):
    if any(len(x)>380 for x in req.history) or sensitive(req.question) or sensitive(req.previous):

        LOG.warning("navigator block=input")
        return DENIED
    req.history=[x for x in req.history if not sensitive(x) and not unrelated(x)]
    if unrelated(req.question):
        return dict(DENIED,answer="I can help with UAE procedures such as driving tests, visas and work permits. That question is outside my scope.")
    if req.previous not in TOPICS:
        req.previous=""
    try:
        question = f"Previous topic: {req.previous}\nCurrent question: {req.question}" if req.previous else req.question
        result = procedure(req.question,req.previous) or await asyncio.to_thread(app.state.agent, question, *([req.history] if req.history else []))
        out=safe_result(result)
        if not out:
            return DENIED
        if not out["sources"]:
            await asyncio.to_thread(count,"zero_sources")
        return dict(**out,device_voice=os.getenv("NAVIGATOR_FREE")=="1",actions=destinations(req.question,req.previous,result),audio_id=remember(out["answer"]),tool_calls={})
    except Exception as exc:
        raise HTTPException(status_code=500, detail="The assistant is unavailable.") from exc


@app.post("/ask/stream")
async def streamed(req:AskRequest):
    return StreamingResponse(stream(req,ask),media_type="text/event-stream",
                             headers={"x-vercel-ai-ui-message-stream":"v1","X-Accel-Buffering":"no","Cache-Control":"no-cache"})

@app.post("/feedback")
def feedback(event:Literal["up","down","citation","action"]):
    if not count(event):raise HTTPException(503,"Feedback unavailable")
    return {"ok":True}

@app.get("/health")
async def health():
    return {"status":"ok"}


app.add_api_route("/speech/{ticket}", playback, methods=["POST"])

# Serve frontend static files
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="127.0.0.1", port=port)