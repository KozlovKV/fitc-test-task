FROM node:24-slim AS styles
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY frontend frontend
COPY receipts/templates receipts/templates
COPY receipts/static receipts/static
RUN npm run css:build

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

FROM base AS runtime
COPY manage.py .
COPY root root
COPY receipts receipts

FROM runtime AS web
COPY --from=styles /app/receipts/static/receipts/app.css receipts/static/receipts/app.css
RUN useradd --system --create-home app && mkdir -p staticfiles && chown app staticfiles
USER app
EXPOSE 8000
CMD ["sh", "-c", "python manage.py collectstatic --noinput && exec gunicorn root.wsgi:application --bind 0.0.0.0:8000 --worker-class gthread --threads 2 --access-logfile -"]
