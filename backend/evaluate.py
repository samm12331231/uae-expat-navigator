"""Run from project root with python -m backend.evaluate [--cohere]."""
import argparse
import json
import os
import statistics
import time
from urllib.request import Request
from urllib.error import HTTPError
from dotenv import dotenv_values
from backend.search import search, embed
from backend.security import provider_open
from backend.voice import CONFIG

# Expected PDF suffix and one-based page, checked against data/pages.json.
PAIRS = [
    ("permit_student", 1, "Who sponsors a university student?", "من يكفل الطالب الجامعي؟"),
    ("virtual_work_residence", 1, "What salary qualifies for remote work residence?", "ما الراتب المطلوب لإقامة العمل عن بعد؟"),
    ("work_permit_mission", 3, "How long is a mission work permit?", "كم مدة تصريح عمل مهمة؟"),
    ("work_permit_overseas", 5, "Documents to hire a worker from abroad", "ما مستندات استقدام عامل من خارج الدولة؟"),
    ("visa_status_change", 1, "Papers for changing visa status", "ما الأوراق المطلوبة لتعديل الوضع؟"),
    ("permit_private_sector", 1, "Validity of private sector residence", "ما مدة إقامة القطاع الخاص؟"),
    ("permit_family", 1, "Which family members can I sponsor?", "من يمكنني كفالته من أفراد الأسرة؟"),
    ("permit_owner", 1, "Does a property owner need a guarantor?", "هل يحتاج مالك العقار إلى كفيل؟"),
]

def rerank(key, question, docs):
    payload = dict(model="rerank-v3.5", query=question,
                   documents=[d["source"]+" "+d["excerpt"] for d in docs])
    request = Request("https://api.cohere.com/v2/rerank", data=json.dumps(payload).encode(),
                      headers={"Authorization":"Bearer "+key, "Content-Type":"application/json"})
    with provider_open(request, timeout=15) as response:
        return [docs[item["index"]] for item in json.load(response)["results"]]

def run(remote, language_filter=None):
    key = os.getenv("COHERE_API_KEY") or dotenv_values(CONFIG, interpolate=False).get("COHERE_API_KEY")
    if remote and not key:
        raise SystemExit("Set COHERE_API_KEY for --cohere")
    embed(["warm up"])
    for language, column in (("English", 2), ("Arabic", 3)):
        if language_filter and language != language_filter:
            continue
        times, hits, misses = [], 0, []
        for pair in PAIRS:
            question = pair[column]
            search.cache_clear()
            if remote:
                time.sleep(7)
            start = time.perf_counter()
            docs = search(question.lower())
            if remote and docs:
                try:
                    docs = rerank(key, question, docs)
                except HTTPError as exc:
                    raise SystemExit(f"Rerank failed with HTTP {exc.code} on {language} question {pair[column]}") from None
            times.append(1000*(time.perf_counter()-start))
            if docs and docs[0]["source"].endswith(pair[0]+".pdf") and docs[0]["page"] == pair[1]:
                hits += 1
            else:
                misses.append(question)
        print(language, hits, "/", len(PAIRS), "median ms", round(statistics.median(times),1), "misses", misses, flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohere", action="store_true")
    parser.add_argument("--language", choices=["English", "Arabic"])
    args = parser.parse_args()
    run(args.cohere, args.language)
