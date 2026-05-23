FROM python:3.11-slim

LABEL maintainer="MiMo Research Team"
LABEL description="MiMo Derivium - Derivatives Analytics Engine"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY pyproject.toml .
RUN pip install -e .

COPY . .

RUN mkdir -p /app/data /app/logs

EXPOSE 8080 9090

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import derivium; print('OK')" || exit 1

CMD ["python", "-m", "derivium"]
