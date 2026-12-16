import asyncio
import json
import re
import sqlite3
from contextvars import ContextVar
from pathlib import Path
from datetime import datetime,timezone
from backend.security import sensitive

emit=ContextVar('emit',default=None)

def count(kind):
    folder=Path.home()/'.config/uae-expat-navigator'
    try:
        folder.mkdir(exist_ok=True,parents=True)
        with sqlite3.connect(folder/'metrics.sqlite',timeout=0.3) as db:
            db.execute('CREATE TABLE IF NOT EXISTS counts(day TEXT,event TEXT,n INTEGER,PRIMARY KEY(day,event))')
            db.execute('INSERT INTO counts VALUES (?,?,1) ON CONFLICT(day,event) DO UPDATE SET n=n+1',
                       (datetime.now(timezone.utc).date().isoformat(),kind))
    except (OSError,sqlite3.Error):
        return False
    return True

def frame(kind,**fields):
    return 'data: '+json.dumps(dict(type=kind,**fields),ensure_ascii=False)+'\n\n'

async def stream(req,handler):
    loop=asyncio.get_running_loop()
    queue=asyncio.Queue()
    closed=False
    def publish(text):
        if closed:raise asyncio.CancelledError
        if not sensitive(text):loop.call_soon_threadsafe(queue.put_nowait,text)
    token=emit.set(publish)
    task=asyncio.create_task(handler(req))
    emit.reset(token)
    try:
        yield frame('start')
        yield frame('data-status',data='Checking service rules and sources…')
        yield frame('text-start',id='answer')
        partial=''
        while not task.done():
            try:
                segment=await asyncio.wait_for(queue.get(),timeout=0.1)
                partial+=segment
                yield frame('text-delta',id='answer',delta=segment)
            except asyncio.TimeoutError:
                continue
        result=await task
        if result['answer'].startswith(partial):
            yield frame('text-delta',id='answer',delta=result['answer'][len(partial):])
        yield frame('text-end',id='answer')
        yield frame('data-result',data=result)
        yield frame('finish')
        yield 'data: [DONE]\n\n'
    except Exception:
        yield frame('error',errorText='Unable to complete this answer.')
    finally:
        closed=True
        task.cancel()
