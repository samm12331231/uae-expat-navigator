# UAE Expat Navigator

A voice-enabled assistant for UAE public services. Ask about driving licences, work permits or residence visas, then open the source behind the answer.

![UAE Expat Navigator chat interface](preview.png)

## Try a conversation

> Can I convert my Pakistani driving licence in Dubai?
> How much does Golden Chance cost?
> What happens if I fail the road test?

The assistant remembers the topic, checks Dubai RTA’s exchange rules, and explains the applicable route. It labels the published driving-school price as an example because fees vary by provider.

| Feature | How it works |
| --- | --- |
| Driving licences | A reviewed table of 60 RTA exchange entries accounts for issuer, nationality and vehicle restrictions. |
| Document retrieval | SQLite combines MiniLM vector search with BM25 across 23 saved PDFs. Citations link to individual pages. |
| Current rules | Optional OpenAI web search checks approved UAE government domains when saved documents lack coverage or the question needs current information. |
| Voice | Browser speech recognition accepts questions. Optional ElevenLabs playback reads answers aloud, with local or device playback as fallback. |

## Run locally

Install Python 3.12 and [Ollama](https://ollama.com/). With Ollama running, execute the following from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
ollama pull all-minilm
ollama pull llama3.2:3b
python -m backend.search
python -m backend.main
```

Open [localhost:8000](http://127.0.0.1:8000). Set `OLLAMA_PORT` if your Ollama instance uses a custom port.

### Optional providers

Set `OPENAI_API_KEY` for hosted generation and government web search. Set `ELEVENLABS_API_KEY` for hosted speech. Use server environment variables or the private file `~/.config/uae-expat-navigator/voice.env`. Hosted generation can receive questions, recent context and excerpts. Hosted speech receives answer text.

The invite preview runs through `backend.demo` with a randomly generated `NAVIGATOR_DEMO_PATH`, one worker, and a loopback-only origin. Treat the link as a bearer credential and keep access logs off. Set `NAVIGATOR_OPENAI_DAILY` and `NAVIGATOR_VOICE_DAILY` to configure the default limits of 40 requests and 6,000 characters per Dubai calendar day. The preview also limits chat and speech per visitor and relies on Cloudflare to set `CF-Connecting-IP`.

## Sources and tests

The [document coverage table](data/coverage.md) shows which PDFs are indexed. The licence rules and example fee were reviewed on 15 December 2026. Confirm current eligibility and charges with the issuing authority before applying. [RTA exchange rules](https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=121) · [RTA testing rules](https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=617) · [Published school price](https://www.excellencedriving.com/en/golden-chance-driving-license)

After reviewing any PDF changes, update the checksum manifest in `data/reviewed.json`, run `python scripts/build_index.py` and rebuild the search index. With Ollama running, run the demo tests from the repository root.

```bash
python -m pytest -q backend/test_{licensing,security,local,guides,evidence}.py
```

Built by [Samyukth Kalathil](https://github.com/samm12331231).
