FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind curl \
    && rm -rf /var/lib/apt/lists/*

# install uv
RUN pip install --no-cache-dir uv

WORKDIR /app/apps/api

# copy dependency manifests first for layer caching
COPY apps/api/pyproject.toml apps/api/uv.lock* ./

RUN uv sync --frozen --no-dev 2>/dev/null || uv sync --no-dev

COPY apps/api/app ./app
COPY apps/api/tests ./tests
COPY packages ./packages

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
