FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

COPY services/api/requirements.txt ./services/api/requirements.txt
COPY services/worker/requirements-opera-dist-hls.txt ./services/worker/requirements-opera-dist-hls.txt
RUN apt-get update \
    && apt-get install -y --no-install-recommends libexpat1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r services/api/requirements.txt
COPY services/api/app ./app
COPY services/worker ./services/worker

EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
