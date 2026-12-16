"""Read only answers the server generated. Never expose the provider credentials."""
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
from collections import OrderedDict
from pathlib import Path
from threading import Lock
from urllib.request import Request
from backend.security import blocked, reserve, provider_open

from dotenv import dotenv_values
from fastapi import HTTPException, Response

CONFIG = Path.home() / ".config/uae-expat-navigator/voice.env"
lock = Lock()
clips = OrderedDict()



def config():
    values = dotenv_values(CONFIG, interpolate=False) if CONFIG.is_file() else {}
    key = (values.get("ELEVENLABS_API_KEY") or os.getenv("ELEVENLABS_API_KEY", "")).strip()
    voice = values.get("ELEVENLABS_VOICE_ID") or "JBFqnCBsd6RMkjVDRZzb"
    return key, voice


def remember(answer):
    ticket = secrets.token_urlsafe(24)
    clean = re.sub(r"\[\d+\]|[*#_]", "", answer).replace("UAE", "U A E").replace("AED", "dirhams")
    with lock:
        clips[ticket] = (time.monotonic(), clean[:1550], None)
        while len(clips) > 50:
            clips.popitem(last=False)
    return ticket


def render(text):
    if os.getenv("NAVIGATOR_FREE")=="1":raise HTTPException(503, "Use device speech")
    if blocked(text):
        raise HTTPException(403)
    text=re.sub(r'AED\s*([0-9,]+(?:\.\d+)?)',lambda m:m[1].replace(',','')+' dirhams',text)
    key, voice = config()
    if key and re.fullmatch(r"[A-Za-z0-9]{10,50}", voice) and reserve("voice",len(text)):
        req = Request("https://api.elevenlabs.io/v1/text-to-speech/"+voice,
                      data=json.dumps({"text":text,"model_id":"eleven_flash_v2_5","apply_text_normalization":"on"}).encode(),
                      headers={"Content-Type":"application/json","xi-api-key":key,"Accept":"audio/mpeg"})
        try:
            with provider_open(req, timeout=12) as r:
                if r.headers.get_content_type().startswith("audio/"):
                    return r.read(), "ElevenLabs"
        except OSError:
            pass
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp)/"voice.aiff"
        subprocess.run(["/usr/bin/say","-v","Samantha","-r","170","-o",str(file)],input=text,
                       text=True,check=True,timeout=18)
        audio = subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(file),"-f","mp3","pipe:1"],timeout=12)
        return audio, "Mac"


def playback(ticket: str):
    with lock:
        item = clips.get(ticket)
        if not item or time.monotonic()-item[0] > 1800:
            raise HTTPException(404)
        created, text, audio = item
        if not audio:
            try:
                audio = render(text)
            except (OSError, subprocess.SubprocessError):
                raise HTTPException(503, "Use device speech")
            clips[ticket] = (created,text,audio)
    return Response(audio[0],media_type="audio/mpeg",headers={"Cache-Control":"private, no-store","X-Voice":audio[1]})
