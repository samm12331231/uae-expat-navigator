FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp HF_HOME=/tmp/hf NAVIGATOR_MODE=local NAVIGATOR_FREE=1 NAVIGATOR_OPENAI_DAILY=0 NAVIGATOR_VOICE_DAILY=0 NAVIGATOR_COHERE_DAILY=25 NAVIGATOR_GROQ_DAILY=100
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements-local.txt .
RUN pip install --no-cache-dir -r requirements-local.txt
COPY scripts/download_model.py scripts/
RUN python scripts/download_model.py
COPY backend backend
COPY data data
RUN python -m backend.search && chmod 444 data/e5.sqlite
COPY frontend frontend
USER 10001
EXPOSE 7860
CMD ["sh","-c","exec uvicorn backend.demo:app --host 0.0.0.0 --port ${PORT:-7860} --no-access-log"]
