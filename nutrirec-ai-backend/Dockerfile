FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=300 \
    PIP_RETRIES=5 \
    HYBRID_MODEL_PROFILE=cbf \
    HYBRID_CBF_FALLBACK=true

WORKDIR /app/nutrirec-ai-backend
COPY nutrirec-ai-backend/requirements-runtime.txt ./requirements-runtime.txt
RUN pip install --index-url=https://pypi.org/simple --no-cache-dir -r requirements-runtime.txt

COPY nutrirec-ai-backend/alembic.ini ./alembic.ini
COPY nutrirec-ai-backend/alembic/ ./alembic/
COPY nutrirec-ai-backend/app/ ./app/
COPY nutrirec-ai-backend/scripts/deploy_entrypoint.py ./scripts/deploy_entrypoint.py
COPY nutrirec-ai-backend/scripts/import_dataset.py ./scripts/import_dataset.py

EXPOSE 8000
CMD ["python", "scripts/deploy_entrypoint.py"]
