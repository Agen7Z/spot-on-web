FROM ghcr.io/astral-sh/uv:0.13.10 AS uv
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev && useradd --create-home --uid 10001 spoton
COPY app ./app
COPY alembic.ini ./
COPY migrations ./migrations
USER spoton
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
