
FROM python:3.12-slim-bookworm

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py database.py ./
COPY tests/ ./tests/

ENV DB_PATH=/data/rental.db

RUN mkdir -p /data

EXPOSE 5000

HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health')"

CMD ["waitress-serve", "--listen=0.0.0.0:5000", "--call", "app:create_app"]
