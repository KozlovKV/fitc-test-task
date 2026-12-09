FROM python:3.14-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.3.2
ENV POETRY_VIRTUALENVS_CREATE=false
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-interaction
FROM base AS tests
RUN poetry install --with dev --no-interaction
COPY manage.py .
COPY root root
COPY receipts receipts
RUN find root receipts -type f -exec chmod 0644 {} + && chmod 0755 manage.py

FROM base AS app
COPY manage.py .
COPY root root
COPY receipts receipts
