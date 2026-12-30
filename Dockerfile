FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    INBOX_DB_PATH=/data/inbox.db

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir -p /data \
    && useradd --system --uid 10001 --user-group --create-home appuser \
    && chown appuser:appuser /data

COPY . .

USER appuser
VOLUME ["/data"]
EXPOSE 5000

CMD ["gunicorn", "--bind=0.0.0.0:5000", "--workers=1", "--access-logfile=-", "app:app"]
