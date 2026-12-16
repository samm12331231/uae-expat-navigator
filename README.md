# UAE Expat Navigator

A voice-enabled assistant for UAE public services. Ask about driving licences, work permits or residence visas, then open the source behind the answer.

![UAE Expat Navigator chat interface](preview.png)

![Navigator answer with citations and official service links](answer.png)

## Try a conversation

> Can I convert my Pakistani driving licence in Dubai?
> How much does Golden Chance cost?
> What happens if I fail the road test?

The assistant remembers the topic, checks Dubai RTA’s exchange rules, and explains the applicable route. It labels the published driving-school price as an example because fees vary by provider.

| Feature | How it works |
| --- | --- |
| Driving licences | A reviewed table of 60 RTA exchange entries accounts for issuer, nationality and vehicle restrictions. |
| Document retrieval | SQLite combines multilingual E5 vector search with BM25 across 23 saved PDFs. Citations link to individual pages. |
| Current rules | Optional OpenAI web search checks approved UAE government domains when saved documents lack coverage or the question needs current information. |
| Voice | Browser speech recognition accepts questions. Optional ElevenLabs playback reads answers aloud, with local or device playback as fallback. |

## Chat interface

The FastAPI server serves the built interface from `frontend/`. Edit `ui/main.jsx`, `ui/style.css` or `frontend/voice.js` and rebuild with `npm ci --prefix ui` followed by `npm run build --prefix ui`. The UI uses React, assistant-ui, Tailwind CSS, Lucide and React Markdown.

## Run locally

Install Python 3.12 and run these commands from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
python scripts/download_model.py
python -m backend.search
NAVIGATOR_FREE=1 python -m uvicorn backend.demo:app --no-access-log
```

Open [localhost:8000](http://127.0.0.1:8000). For local generation, install Ollama, run `ollama pull llama3.2:3b` and use `python -m backend.main` without free mode.

### Optional providers

Set `OPENAI_API_KEY` for hosted generation and government web search. Set `ELEVENLABS_API_KEY` for hosted speech. Use server environment variables or the private file `~/.config/uae-expat-navigator/voice.env`. Hosted generation can receive questions, recent context and excerpts. Hosted speech receives answer text.

The invite preview runs through `backend.demo` with a randomly generated `NAVIGATOR_DEMO_PATH`, one worker, and a loopback-only origin. Treat the link as a bearer credential and keep access logs off. Set `NAVIGATOR_OPENAI_DAILY` and `NAVIGATOR_VOICE_DAILY` to configure the default limits of 40 requests and 6,000 characters per Dubai calendar day. The preview also limits chat and speech per visitor and relies on Cloudflare to set `CF-Connecting-IP`.

## Sources and tests

The [document coverage table](data/coverage.md) shows which PDFs are indexed. The licence rules and example fee were reviewed on 15 December 2026. Confirm current eligibility and charges with the issuing authority before applying. [RTA exchange rules](https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=121) · [RTA testing rules](https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=617) · [Published school price](https://www.excellencedriving.com/en/golden-chance-driving-license)

After reviewing any PDF changes, update the checksum manifest in `data/reviewed.json`, run `python scripts/build_index.py` and rebuild the search index. Run the demo tests from the repository root.

```bash
python -m pytest -q backend/test_{licensing,security,local,guides,evidence,delivery}.py
```

Built by [Samyukth Kalathil](https://github.com/samm12331231).

## Render Free

[Open the Render Blueprint](https://dashboard.render.com/blueprint/new?repo=https://github.com/samm12331231/uae-expat-navigator) and review the single free web service in [render.yaml](render.yaml). The Docker build checks the model and tokenizer hashes and creates a read-only SQLite index. Both the UI and API use the same origin. Health check at `/health`. No keys required. Automatic deployments are off.

[Free services](https://render.com/docs/free) sleep after 15 idle minutes. Allow for a cold start. Usage counters and feedback are ephemeral. Rate limits can be shared across visitors behind a proxy. Keep provider billing disabled. A local quota can reset on restart.

```mermaid
flowchart LR
    UI[React and assistant-ui] -->|POST /ask/stream| API[FastAPI]
    API --> Rules[Reviewed procedures]
    API --> Search[FTS5 and E5 via sqlite-vec]
    PDFs[Reviewed PDFs] -->|Build time| Search
    Search --> Rank[Reciprocal rank fusion]
    Rank --> Optional[Optional Cohere and Groq]
    Rank --> Evidence[Cited passage]
    Optional --> Evidence
    Rules --> SSE[Answer and portal links]
    Evidence --> SSE
    SSE --> UI
```

With `NAVIGATOR_FREE=1`, reviewed routes answer directly. Other questions can return a matching passage to inspect. Browser speech playback replaces hosted speech. OpenAI search and ElevenLabs are disabled. Optional server variables `GROQ_API_KEY` and `COHERE_API_KEY` enable generation and close-match reranking respectively. These send questions and excerpts to providers. Confirm provider terms and quotas first. The reranker considers six passages when the score gap is below 0.005.

## Retrieval regression results

Run `python -m backend.benchmark` with the index built. This synthetic tuning set uses 20 intent and page pairs with five wording variants per language, including colloquial Arabic prefixes. Confusable pages include mission and overseas permits, eligibility and fees, and different exchange countries. All indexed passages compete. Only the first matching PDF and page count. Timings are local warm CPU retrieval with the query cache cleared, excluding generation and network time.

| Language | Queries | Top 1 | MRR@10 | nDCG@10 | Recall@50 | Median |
|---|---:|---:|---:|---:|---:|---:|
| English | 100 | 80% | 0.847 | 0.881 | 100% | 13.6 ms |
| Arabic | 100 | 86% | 0.914 | 0.936 | 100% | 13.8 ms |

These results measure page retrieval on known examples. Answer faithfulness, unseen questions and live latency require separate tests. The optional `--cascade` benchmark uses a Cohere key and consumes provider quota. It was excluded from this table.

## Monitoring and resident testing

The weekly [portal check](scripts/check_portals.py) flags changed or unreachable pages for human review. Initial checks returned HTTP 500 for ICP validity and Golden Residency. Verify those destinations manually before relying on them. After review, run `python scripts/check_portals.py --baseline` and inspect the diff. A content hash alone cannot establish the current rule.

For a pilot with 15 to 20 consenting residents, rotate three tasks across English and Arabic. Ask participants to find a Dubai visa status page, identify a licence route and locate work permit documents. Use fictional scenarios and stop before entering identifiers. Record completion without help, wrong destinations, time and citation use per task. Report completed tasks divided by attempted tasks and tasks with a citation click divided by attempted tasks. The app stores daily event totals only, so measure unique task outcomes separately. No resident results have been collected.
