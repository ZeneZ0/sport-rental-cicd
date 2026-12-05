# Base image
FROM python:3.12-slim-bookworm

# Image metadata
LABEL org.opencontainers.image.title="Sport Rental API"
LABEL org.opencontainers.image.description="REST API for sports equipment rental"
LABEL org.opencontainers.image.source="https://github.com/ZeneZ0/sport-rental-cicd"

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DB_PATH=/data/rental.db

# Application working directory
WORKDIR /app

# Create an unprivileged application user
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid appgroup --create-home appuser \
    && mkdir -p /data \
    && chown appuser:appgroup /data

# Install dependencies before copying application code
COPY requirements.txt ./

RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

# Copy application source code and automated tests
COPY app.py database.py ./
COPY tests/ ./tests/

# Run the application as a non-root user
USER appuser

# Application port
EXPOSE 5000

# Graceful Waitress shutdown
STOPSIGNAL SIGINT

# Check application health
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=3); assert r.status == 200"]

# Start the application
CMD ["waitress-serve", "--listen=0.0.0.0:5000", "--call", "app:create_app"]
